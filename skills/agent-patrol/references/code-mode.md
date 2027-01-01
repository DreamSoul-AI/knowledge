# Code Mode 用法与接口边界

此包提供增量原生置顶读取、显式目标读取、批次校验与派发保护。协调器在宿主的 V8 Code Mode 中运行，不能依赖 Node.js 全局对象；本地 JavaScript 测试使用 Node.js。缓存文件由 `exec_command` 调用 PowerShell/.NET 写入；持久派发台账是另一条独立路径，由同版 conversation-management 的 Python 标准库脚本维护，旧脚本路径保留转接。当前实际验收环境是 Windows、PowerShell、Node.js v24.20.0 和 Python 3.13.9；其他系统、较旧版本及完整跨平台 shell 适配未验证。`exec_command` 的 PowerShell 命令适配不能直接假定在任意宿主可用。

通过同版 knowledge-install 单选 agent-patrol 时，由 skill_dependencies 先选 conversation-management。单选后者不会加装巡检。手动复制和旧部署须核两包齐备、来自同版，保留已配置的原缓存和原台账。批量协调器需要同一技能根并列的完整 `conversation-management` 和 `agent-patrol`，两包来自同一已核版本。旧 V8 加载片段须先注入公共导出，缺依赖停止，不能改走 Dashboard 或重建空台账。原生置顶选择和发送前的置顶复核仍由巡检负责。完整安装时保留 `skills/agent-patrol/` 内的 `scripts/`、`references/`、`agents/` 与 `tests/`。把 `SKILL_DIR` 指向本机完整安装目录、`PROJECT_DIR` 指向本轮获准工作的仓库/目录；不要把缓存或派发台账写到只读技能目录。配置示例见 [config.example.json](config.example.json)。

## 加载模块并读取实时置顶

下面是可复制的 Code Mode 起步示例。按实际位置替换路径，沿用经确认的原缓存和派发目录；排除列表只放本轮明确排除的目标键。首轮会读取范围内会话，后续必须复用同一缓存目录，不能每轮重置。

```javascript
const SKILL_DIR = 'C:/path/to/skills/agent-patrol';
const PROJECT_DIR = 'C:/path/to/authorized-project';
const cacheDirectory = PROJECT_DIR + '/.tmp/agent-patrol/incremental';
const psQuote = value => `'${value.replaceAll("'", "''")}'`;

async function loadReviewed(path, conversationBatch) {
  const loaded = await tools.exec_command({
    cmd: 'Get-Content -Raw -Encoding utf8 -LiteralPath ' + psQuote(path),
    workdir: PROJECT_DIR, max_output_tokens: 30000,
  });
  if (loaded.exit_code !== 0) throw new Error(loaded.output);
  const record = {exports: {}, conversationBatch};
  new Function('module', loaded.output)(record);
  return record.exports;
}
const common = await loadReviewed(SKILL_DIR + '/../conversation-management/scripts/conversation_batch.js');
const coordinator = await loadReviewed(SKILL_DIR + '/scripts/agent_coordinator.js', common);

const context = await coordinator.runIncrementalCodeMode(tools, {
  repo: PROJECT_DIR,
  cacheDirectory,
  excludeKeys: [], // add only explicit per-user exclusions from local configuration
  concurrency: 6,
});
// Agent reviews context.conversations and chooses useful, authorized next steps.
// A complete read or an idle status does not itself authorize a message.
```

`runIncrementalCodeMode` calls the host's `mcp__codex_app__list_threads` and `mcp__codex_app__read_thread`, and fetches current pinned membership on every round. The cache is a continuation checkpoint, not a frozen target list: newly pinned targets join the next round; removed targets leave the active scope, while their checkpoint is retained and already running work is not cancelled. Re-pinned targets can resume the retained checkpoint. Target and assignment totals are not capped at the concurrency setting; calls drain the full supplied batch while concurrent requests remain bounded (maximum 32). Exclusions come from the caller's local configuration; do not add a personal blacklist to the shared skill. The adapter requests `limit: 50`, but that argument describes the recent-thread list: a real call with `limit: 1` returned 19 pinned keys and 19 pinned metadata rows. Determine usable scope from the pinned section's returned keys and one-to-one valid metadata, not by comparing its count with `limit`. Missing, duplicate or malformed entries are recorded as scope issues and skipped individually; other verified targets can continue. Synthetic tests process a complete 52-entry response. The real host evidence covers 19/19 returned pinned entries, not a host roster larger than 50, so the package does not claim that the host's list response is untruncated for every possible roster size. It writes context/checkpoints only under `cacheDirectory`, skips unchanged bodies only when the host supplies a matching update stamp, preserves pagination gaps, and stops on identity or version mismatch.

`runIncrementalCodeMode` runs in the host's V8 Code Mode and must not assume Node globals such as `Buffer` or `require`. Cache names use bounded host/thread path components. UTF-8 JSON is encoded in pure JavaScript and written through `exec_command` using PowerShell/.NET `System.IO.File`; each target is written to a temporary file and moved into place so later rounds can replace it. Results distinguish `read_complete` from `persistence_complete`; overall `complete` is true only when both are true. The aggregate receipt is serialized in its final successful state, so the returned object and committed `context.json` agree. A target write failure is attached to that target and does not prevent other checkpoints from being saved; an aggregate write failure is returned separately and leaves the previous aggregate round in place. Local Node tests exercise the coordinator without `Buffer` or `require` and simulate host file operations, but they do not prove an actual Code Mode cache write.

历史读取/缓存实测属于下文列出的旧版本。本次抽取后的宿主加载、真实读取和发送均需另验。新接入显式读发可只用对话管理包。巡检上下文仍由本适配器派发，发送前重查置顶身份。暂停目标先沿原配置排除，必要时传 pausedKeys，不能将 notLoaded 资格视为业务恢复授权。发送使用原台账的绝对 stateDirectory，示例位置仅作示意。旧 schema、标记、回执、检查点和待核状态原位复用，不改名、清空或重复建账。

## Dry-run one explicit assignment

Dry-run requires a target already returned by the context. It does not send a message.

```javascript
const target = context.conversations.find(row => row.selected === true);
if (!target) throw new Error('No selected target in the current read');
const batch = {
  schema: 'dashboard-agent-dispatch/v1',
  batch_id: 'preview-2026-12-19-01',
  round_id: context.round_id,
  selection_revision: context.selection_revision,
  assignments: [{
    target_key: target.target_key,
    task_key: 'example-follow-up',
    stage_id: 'verify-result',
    prompt: 'Continue the already authorized task; report the actual artifact and verification.',
  }],
};
const preview = await coordinator.dispatchExplicitCodeMode(tools, {
  repo: PROJECT_DIR,
  python: 'python',
  scriptDirectory: SKILL_DIR + '/scripts',
  stateDirectory: PROJECT_DIR + '/.tmp/agent-patrol/dispatch',
  context,
  batch,
  mode: 'dry_run',
  idleOnly: true,
  confirm: true,
});
```

The example assignment is illustrative only. Replace its target and task with a real in-scope item before previewing. The library requires the assignment to match the current selected context and performs a fresh read before any send.

## Sending only with real current authorization

The send path rejects a batch without explicit user authorization, its source message reference and quote, and the full approved target list. Never copy placeholder values into a live batch. Construct `authorization` only from the actual user instruction that covers this task and those exact targets:

```javascript
const authorization = {
  user_approved: true,
  source_message_ref: '<actual user-message link or ID>',
  quote: '<exact relevant authorization from that message>',
  approved_targets: [target.target_key],
};
const result = await coordinator.dispatchExplicitCodeMode(tools, {
  repo: PROJECT_DIR,
  python: 'python',
  scriptDirectory: SKILL_DIR + '/scripts',
  stateDirectory: PROJECT_DIR + '/.tmp/agent-patrol/dispatch',
  context,
  batch: {...batch, authorization},
  mode: 'send',
  idleOnly: true,
  confirm: true,
});
// Inspect every assignment outcome. A successful tool call is only transport evidence.
// Re-read the original target and verify its artifact before recording business completion.
```

Sending rechecks live status, current pinned scope where applicable, source version and duplicate task marker. It writes a durable per-project journal before the send and reads the target again afterward. Unknown results remain `needs_reconcile`; do not blindly retry. `accepted_by_tool`, `delivered`, or `started` are not task completion. Inspect the original conversation and its real artifact, then independently verify the task's acceptance criteria. The journal's `reconcile` command is not exposed as an automatic retry path.

The host adapter uses the Code Mode tool names `mcp__codex_app__list_threads`, `mcp__codex_app__read_thread`, `mcp__codex_app__send_message_to_thread`, and `exec_command`. Python is a separate dependency of the local dispatch journal (`agent_dispatch_state.py`), not context reading or cache persistence. Unit tests cannot prove a real send or business outcome. At the original candidate snapshot, all 16 target cache writes failed with `Buffer is not defined`. A real V8 check of source SHA-256 `52F5D086426C6C61401A607871D64A2CE146B759675A546F43181F4D30CBBF0D` then read and persisted 16 targets in two rounds (11 reused on round two, no sends), but exposed a disk/return receipt mismatch. The receipt-order fix at commit `c730af4830037032ba08db6d45d438e0c128f631` passed a real read-only incremental check: all 16 target rows matched, stale errors were cleared, and `complete`, `read_complete`, `persistence_complete`, and `persistence` matched between the returned result and disk aggregate; sends and temporary files were both 0. This final check covered 16 local pinned targets (8 with known live status); remote hosts, larger rosters, and live dispatch remain outside its evidence. Live dispatch through this package remains unvalidated.

## Local unloaded conversation continuation

The patrol adapter with the common module preserves native `notLoaded` as `host_state`; its generic `status` remains `unknown`. It never relabels it as `idle`. A separate `resume_eligibility` projection may qualify a **local** unloaded conversation only when its identity/version match, public context is continuous and complete, no pending cursor or active flag remains, and the latest turn is explicitly `completed` with an explicit empty `error` and valid start/completion timestamps. Remote unloaded conversations, actual unknown/paused/error runtime states, missing terminal metadata, and incomplete public context remain blocked. Eligibility is evidence for the dispatch guard, not task authorization or business completion.

An unchanged unloaded cache still requests fresh latest-turn metadata. Completing a carried pagination scan also refreshes that terminal evidence. `observed_updated_at` and `observed_latest_turn` describe separately observed metadata; they do not certify body continuity. On a page failure, the raw observed `host_state` survives, current public excerpts are cleared, and previous trusted excerpts are retained only under `last_verified_evidence`. A historical page is never substituted for a latest-turn observation. A blocked/read-failed target produces its own outcome without preventing independent valid targets from proceeding.

Source versions must be finite nonnegative numbers. For every returned turn page, embedded item page and item continuation, an explicit `hasMore` must be boolean and agree with the presence of a nonempty string cursor; contradictory or malformed pagination metadata blocks that target. Explicit page order must be supported. Legacy responses without `hasMore` retain their cursor-based contract. `body_pagination_checked` records this validation independently from `complete`; it does not itself establish continuity. Unloaded caches predating that marker are re-read rather than inheriting an unchecked complete-body claim. These checks also run on cache metadata probes and both live dispatch reads; a malformed fresh response cannot be bypassed by previously valid context.

Validated anchors and pending scans also retain `checkpoint.pagination_checked`. A later read failure clears the current-body claim while preserving this checkpoint provenance, so recovery must still reach the trusted old anchor. It must not reinterpret an interrupted incremental read as a fresh initialization and skip the body gap. Only older caches without either validation marker are initialized again.

Sending a qualified unloaded continuation requires the existing durable journal and the same genuine current authorization used by ordinary sends. The coordinator checks identity, version, latest turn and duplicate marker before claiming; after a successful claim it re-reads immediately before sending. New/active turns, changed versions, changed identity or new markers prevent the send. A claimed pre-send failure remains `needs_reconcile` with `send_not_attempted: true`; it is not automatically unlocked. A send with unknown outcome also remains `needs_reconcile`, and the journal prevents a repeat send. Reconcile only through the existing explicit recovery contract and verified evidence; an old completed turn returned after sending cannot establish a new stage starting.

These are separate host reads and send operations, without an atomic host compare-and-send primitive. The final read narrows the race; it cannot eliminate a host-side change after that read. Pure mock tests prove guard behavior, not real host scheduling or completion. This extension applies to the paired coordinator path; it does not add unloaded continuation to the legacy Dashboard `runPatrol` path.

## Dashboard-only compatibility boundary

The legacy `dispatchCodeMode` / `runPatrol` integration also expects Dashboard `scripts/patrol_scope.py`, `patrol_coverage`, `patrol_report`, `sync`, and `serve_dashboard` components. Those Dashboard service files are not bundled here. Do not use that path as the standalone skill entry. The Dashboard-free path with both packages is `inspectTargets` / `runIncrementalCodeMode` followed by `dispatchExplicitCodeMode` for a real explicit-target context.

## Re-run package tests

From this skill directory, run:

```powershell
node --test --test-reporter=tap tests/scripts/*.cjs tests/web/*.cjs
python -B -m unittest discover -s tests/scripts -p '*.py' -v
```

The paired Node suite is run in the package's local Node runtime; its Code Mode persistence case evaluates the coordinator in a separate V8 context without `Buffer` or `require` and simulates the host file tool contract. The package contains two self-contained Python test modules for the separate local dispatch journal. Dashboard's five service-dependent Python integration tests are intentionally not copied into this package and are not included in its standalone claims.

## 版本、读取窗口与首次建账

所有目标的初读和派发前回读都须有一致的有限非负数 updatedAt。缺版本、负值或版本变化须补读，不能据旧公开文本认领任务。

首次只取最近窗口，补足窗口内消息页。complete 和 window_complete 仅表示当前请求窗口或到原锚点的增量连续读完。history_complete 单列历史是否已核到底，旧缓存没有此依据时按未证实处理。checkpoint.history 的 older_cursor 和 source_version 保存初始窗口前的已知缺口，与本轮未读完的 checkpoint.pending 分开。无明确末页证据时不推断全历史覆盖。版本变化后旧游标只作历史定位，不能直接用于新版。需完整历史时按获准范围另走 conversation-review。

常规接续要求原 dispatch.json 已存在。缺文件、锁冲突、读取失败或原状态位置不明时停止，先核原路径及备份。旧 schema 1 原位可用，不因升级重建。只有已确认从未使用过此范围的台账且明确获准首次建账，才单独用已核脚本执行：

```powershell
python -B -X utf8 $journalScript --store $absoluteStore initialize --input $firstUseApproval
```

首次授权 JSON 必须含 authorize_initialize 和 first_use 两个布尔真值、与 --store 对应的本机规范绝对路径 store、非空且不少于八个字符的 source_message_ref 和 quote。原话和定位只保留在获准的本机状态，不入共享包。初始化不会发送、覆盖旧账或授权业务。手动核对已保存的来源后，才按本轮授权继续。不得因路径遗失改用新空账。
