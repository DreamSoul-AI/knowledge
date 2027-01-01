# 指定对话的批量读取与发送

先按[原生工具边界](native-tools.md)确认本轮宿主、授权和具体会话身份。适用于明确指定的 Codex 目标。置顶发现、周期检查、项目排除、阶段选择与恢复资格仍由 agent-patrol 管理。模块不批量移动、重排、改名、归档或恢复业务，也不访问 Dashboard 服务。

## 只读与预览

使用已核版本的[公共模块](../scripts/conversation_batch.js)。在宿主 V8 Code Mode 内由调用者提供已核脚本绝对路径 scriptPath、授权目标 targets 和上一轮公开结果 previous。每个目标提供 hostId、threadId；不按标题推定身份。将暂停任务从选集中排除。仅授权观察时可标 paused 或 manual_hold，或在 pausedKeys 给出 hostId:threadId 键，防止进入发送。没有上轮结果时 previous 可为 undefined。

```javascript
const quote = value => "'" + value.replaceAll("'", "''") + "'";
const source = await tools.exec_command({
  cmd: 'Get-Content -Raw -Encoding utf8 -LiteralPath ' + quote(scriptPath),
  max_output_tokens: 30000,
});
if (source.exit_code !== 0) throw new Error(source.output);
const record = {exports: {}};
new Function('module', source.output)(record);
const api = record.exports;
const context = await api.inspectTargets(tools, targets, {previous, pausedKeys, concurrency: 4});
```

只提取用户公开文本、助手公开更新和最终回答。保留原上下文的 conversations 和 checkpoint，缺页按目标接续，版本变化先重核。调用者核对本轮真实范围，不能从历史消息推断新的授权。无明确任务到此停止。

有已确认的任务、阶段和拟发正文时，使用当轮选中的完整可读行 row。下例的 batchId、taskKey、stageId 和 prompt 由调用者提供。每目标每轮合成一条，任务阶段标记在同一台账内须唯一，重试沿原标记。

```javascript
const batch = {
  schema: 'dashboard-agent-dispatch/v1', batch_id: batchId,
  round_id: context.round_id, selection_revision: context.selection_revision,
  assignments: [{target_key: row.target_key, task_key: taskKey, stage_id: stageId, prompt}],
};
const preview = await api.dispatchExplicitCodeMode(tools, {context, batch});
```

预览会重读目标身份与版本，不发送。上下文不全、未知、暂停、状态变化或范围不符时先核差异。公共入口不自行启用未加载接续。置顶上下文回巡检适配器，不可删除范围标识。

## 获准后发送与回查

正式调用前按[委派回报](delegation.md)核授权。仅在用户已许可对应工作和全部目标时，给 batch.authorization 提供 user_approved 为 true、原话定位 source_message_ref、准确原话 quote 和 approved_targets 完整键列表。程序只校验字段与目标，授权含义由实际执行者负责确认。

沿同一 dispatchExplicitCodeMode 入口显式指定 mode 为 send，并提供 repo、python、scriptDirectory（本包已核 scripts 绝对目录）、stateDirectory（已确认的原派发目录）。主机需提供读、发、exec_command 和 apply_patch，当前文件适配用 PowerShell 与 Python 标准库。发送前检查原 dispatch.json，保留 schema 1、既有 dashboard-task 标记和任务历史。同一批次经两个技能接续必须使用同一状态目录。缺少原状态位置或文件异常先核，不改用临时空账。旧 agent-patrol 脚本路径转调用[同一台账实现](../scripts/agent_dispatch_state.py)。底层 dispatchBatch 供受控适配器使用，正式发送必须有持久 claim、finish 支持，不能用模拟台账。

按目标看结果。ready 仅表示可预览，accepted_by_tool 只证明工具接收。对未确认送达、pending、needs_reconcile 或台账落盘异常先回读原会话标记、回复与回执，不自动重发。原任务已接收的保留。只有独立证明发送从未尝试、回读无标记且当前获准重试，才由协调方按原记录和证据执行 reconcile，复用同一目标和阶段。业务完成另看成果。

离线验证可在包根执行 node --test tests/test_conversation_batch.cjs，使用合成目标和假后端。[隔离测试](../tests/test_conversation_batch.cjs)不证明真实宿主接入、消息送达或业务完成。

## 版本、读取窗口与首次建账

所有目标的初读和派发前回读都须有一致的有限非负数 updatedAt。缺版本、负值或版本变化须补读，不能据旧公开文本认领任务。

首次只取最近窗口，补足窗口内消息页。complete 和 window_complete 仅表示当前请求窗口或到原锚点的增量连续读完。history_complete 单列历史是否已核到底，旧缓存没有此依据时按未证实处理。checkpoint.history 的 older_cursor 和 source_version 保存初始窗口前的已知缺口，与本轮未读完的 checkpoint.pending 分开。无明确末页证据时不推断全历史覆盖。版本变化后旧游标只作历史定位，不能直接用于新版。需完整历史时按获准范围另走 conversation-review。

常规接续要求原 dispatch.json 已存在。缺文件、锁冲突、读取失败或原状态位置不明时停止，先核原路径及备份。旧 schema 1 原位可用，不因升级重建。只有已确认从未使用过此范围的台账且明确获准首次建账，才单独用已核脚本执行：

```powershell
python -B -X utf8 $journalScript --store $absoluteStore initialize --input $firstUseApproval
```

首次授权 JSON 必须含 authorize_initialize 和 first_use 两个布尔真值、与 --store 对应的本机规范绝对路径 store、非空且不少于八个字符的 source_message_ref 和 quote。原话和定位只保留在获准的本机状态，不入共享包。初始化不会发送、覆盖旧账或授权业务。手动核对已保存的来源后，才按本轮授权继续。不得因路径遗失改用新空账。
