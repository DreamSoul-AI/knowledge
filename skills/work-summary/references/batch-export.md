# 批量取材 batch-export

将本人确认过的来源清单和时间窗变成逐会话 Markdown，供 Agent 阅读、归并和独立对稿。脚本只处理明确列出的 Codex JSONL 文件，不查找账号下的其它对话，也不生成最终总结或调用下游写入。

## 安装与运行

使用 Python 3.10 及以上和标准库。完整安装 `work-summary` 与 `conversation-review` 两个目录，默认并列放在同一技能根下；批量入口调用后者的 `scripts/records.py`，不复制公开消息解析规则。普通工作总结仍可直接读文档，不必调用此工具。

从仓库根运行随包的合成示例：

```sh
python -B -X utf8 skills/work/work-summary/scripts/export_sources.py --manifest skills/work/work-summary/examples/batch/manifest.json --output /path/to/local-export
```

安装目录不相邻时加 `--review-skill /path/to/conversation-review`。路径含空格时按当前 shell 引号规则引用。输出目录仅用于本轮取材，保留在项目临时目录，不把真实来源、摘录或个人路径放进技能包。

## 清单与冻结边界

参考 [可运行清单](../examples/batch/manifest.json)。窗口同时填写带 UTC 偏移的起止时间、显示偏移和边界：`(start,end]` 用于从上次截止继续，`[start,end)` 用于右侧开放的窗口。脚本不代替本人确认范围。

每个来源填写稳定 `id`、真实 `session_id`、相对清单或绝对文件路径。`freeze.max_bytes` 是已取得快照的字节截止，`freeze.sha256` 是该前缀的 SHA-256；可再指定已取得的 `through_id`，它必须出现在完整记录中。追加内容不会越过原字节截止，尾部未闭合行留下缺口。修改源前缀或找不到截止时该来源失败，其它来源继续。

默认只导出 `user` 和 `final_answer`，按本轮授权可加 `commentary`、`relay`。消息 ID、原行号、时间、文字哈希和 Markdown 行号保留在机器索引。缺失时间不猜归属，原生耗时校验失败保留未知，不用时间戳差推算。

正文为空字符串的公开记录只在 `empty_public_records` 中保留定位，不生成空白章节；包含空格或换行的原话仍逐字符保留。

## 父子与别名映射

普通来源的 `id` 与 `session_id` 相同。已独立核验的父子或别名关系通过清单中的 `identity.proof` 引入带哈希的 `verified-session-mappings-v1` 文件，示例见 [映射结构](../examples/batch/mappings.example.json)。证明文件记录精确源 ID、真实会话及核验入口，而非标题相似。

子会话还要显式确认 `include_inherited_public: true`；程序会核对首条子会话元数据中的 `parent_thread_id`、`forked_from_id` 与随后嵌入的父会话身份。它只支持已验证的这一继承形态，陌生元数据序列留待核。别名关系依赖调用者事先完成的独立宿主核验；附一个证明文件不等于程序自行发现或证实了别名。映射不扩大清单的时间窗与公开消息选择。

## 续跑与检查

`index.json` 每完成一个来源就原子更新，列出仍未处理的 ID；逐源 JSON 是稳定续点。同一命令复跑会重新核冻结前缀及已导出文件哈希，复用成功结果、重试失败来源。人工改过的导出 Markdown 保留并报错，另选输出目录后继续。输出锁避免两个写入者同时操作；进程异常退出留下锁时，先确认原进程已退出、保留已有产物，再移除锁续跑。

源 ID 保持原样，但必须在不区分大小写的文件名规则下唯一；`sample` 与 `SAMPLE` 会在任何输出写入前被拒绝。单源回执只认领带 `work-summary-source-export-v1` 标记且 ID／会话相符的本工具产物，已有陌生 JSON 或早期无标记候选回执原样保留，改用新输出目录。

`index.md` 提供可点的逐会话入口。状态为 `exported`、`empty_window`、`partial` 或 `unread`；退出码 0 表示技术读取无缺口，2 表示存在缺口，1 表示请求或运行入口错误。`semantic_coverage` 始终为 `not_evaluated`：读完后仍由 Agent 判断重要性、事项归并、合理压缩和漏项。

当前批量入口只接 Codex JSONL。Antigravity、Markdown 等已有材料沿 `conversation-review` 对应正式入口读取，另保留其覆盖边界；不将不同平台原件强制改写成 Codex 日志。

## English usage

Install the complete `work-summary` and `conversation-review` folders together. The batch command reuses the latter's public-record parser and needs Python 3.10+ with the standard library. Pass `--review-skill` when they are not siblings. The runnable synthetic manifest uses exact source paths, offset-aware start/end times, an explicit interval boundary, frozen byte limits and prefix hashes; an optional record cutoff must exist. No account discovery is performed.

Output consists of one Markdown transcript and traceable JSON receipt per source, plus Markdown/JSON indexes. The default public selection is user requests and completed final answers; commentary and relays require explicit selection. Reasoning, tool payloads and records outside the selected scope are not emitted. Verified child/alias mappings require exact, hashed external evidence; child headers and inherited public scope are additionally checked. Native duration failures stay unknown.

Rerun the same command to reuse validated exports and retry failed sources. Source prefixes and generated artifacts are checked again; manual output edits are preserved. A lock prevents concurrent output writers. Exit codes are 0 for a clear technical export, 2 for partial/unread sources and 1 for an invalid request. Read the exported material and independently assess factual coverage: this tool does not summarize, publish, install skills or update logs/boards. The initial batch adapter is Codex-only; use the existing review adapters separately for other formats.

Source IDs retain their spelling but must be unique under case-insensitive portable filename rules. Collisions are rejected before any output write. Existing source receipts require this tool's versioned schema and matching source/session identity; unowned JSON and early unmarked candidate receipts are preserved, so use a fresh output directory for those versions.
