# 会话归属与诊断

## 桌面、CLI 和 ACP

- CLI 新建与接续以实际回执和会话 ID 为准。桌面导入会复制内容，须回读导入后的新 ID，不按同名假设更新了原对话。[官方按 ID 接续与导入](https://antigravity.google/docs/cli/commands/resume/)
- 需要核对目标归属又无需重放历史时，使用 `agy acp --sandbox`：先发 `initialize` 确认 `sessionCapabilities.resume`，再发 `session/resume`（指定已核 ID、工作目录和本轮 MCP 配置），接续成功后再发 `session/prompt` 并回读 `session/update`；`session/load` 会重放历史，仅在明确需要读取历史时使用。
- 收到「属于其他 App」、目标不存在或无权限时，停止向该入口发任务并原样报告状态，不擅自切换应用或新建替代会话。[Google ACP 用法](https://antigravity.google/docs/cli/acp/) · [ACP 无重放接续协议](https://agentclientprotocol.com/protocol/v1/session-setup#resuming-sessions)

## 终端沙箱前置

Windows 终端沙箱要求 Windows 11 24H2 及以上（含 2026 年 8 月或更新系统补丁）。调用前先核实际 CLI `--help`；参数不支持或沙箱不可用时报告缺口，不静默去掉 `--sandbox` 续跑。[官方终端沙箱](https://antigravity.google/docs/sandbox/?tab=cli)

## 桌面桥接操作（Antigravity ↔ Codex）

仅在桌面已接入本地 Stdio MCP 桥接（如 `codex-bridge`）时使用：

1. **先核工具 schema 与版本**：调用 `codex_status` 确认本机 `codex.exe` 路径与版本；按实际 schema 传参（`codex_queue` 用 `thread`、`message` 及可选 `cd`；`codex_resume` 用 `session_id`、`prompt`）。
2. **忙闲检查与写锁保护**：
   - 发前实时查目标忙闲。**目标正在运行时，绝不直接对它调用 `codex_queue`**，改走下节空闲顶层中继或共享交接文件。
   - 遇到 `-32600` 且明确为 `active writer` 时，不抢锁、不停目标、不反复 `exec resume`；其他 `-32600` 按实际错误排查。
   - 目标空闲时入队一次并保存回执；结果不明先回读目标，确认未投递再决定是否重发。
3. **时间戳与过期防重放**：队列消息开头带 `[发送时间: YYYY-MM-DD HH:MM:SS +08:00]`（可由桥接层自动注入）与唯一消息 ID；休眠对话延后出队时，先对照最新进度和 PR，已被覆盖的旧指令直接跳过。
4. **固定共享交接文件（严禁 Computer Use）**：长期跨回合协作统一使用约定共享文件（如 `.tmp/antigravity-codex-bridge/collab-sync.md` 中的「固定共享交接」节），严格**只追加不覆盖**，每条写明**北京时间、发送方向、唯一消息 ID 和正文**，收到后追加引用同一 ID 的回执。当 Codex 无法经 CLI/ACP 直推 Antigravity 桌面原对话时，如实写入该共享文件由 Antigravity 读回，**严禁改用 Computer Use 或浏览器去点击/读取 Antigravity 桌面窗口发消息**。

## 跨宿主原样中继

主目标正在运行时，从已授权范围挑一个当下实时确认空闲（`idle` / `task_complete`）且具备 `send_message_to_thread` 能力的顶层对话作中继（未加载或状态未知不当空闲；无合适空闲中继时只写共享交接文件并汇报）。

- **原样转发**：中继核准目标 `threadId` 后，将待转发正文**逐字原样**传入 `send_message_to_thread`（不摘要、不改写、不删改换行/标点/代码块/链接；转发说明另记，不混进正文）。
- **权限边界**：传递授权与执行授权分开——接收方仍按本人授权决定是否执行；投递被权限或自动审批拒绝时，保留原文与原因并报告未送达。
- **回读确认**：保存投递回执并按需回读接收端核对原文一致，结果不明先查回执不重复发送。

## 沙箱内 Codex 诊断

在获准命令范围内排查沙箱内启动 Codex 时，可用单次只读探针：

```powershell
codex -s read-only -a never exec --json --ephemeral --skip-git-repo-check "<合成提示>"
```

按顺序核对子进程启动、会话建立、`turn.completed` 事件、退出码与真实回复；出错时标明卡在哪一阶段，提取脱敏错误分类、退出码、工作目录和版本。[Codex 非交互模式](https://developers.openai.com/codex/noninteractive/)
