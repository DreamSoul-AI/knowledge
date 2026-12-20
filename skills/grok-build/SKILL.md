---
name: grok-build
description: 通过独立 Grok Build CLI（grok，含合并过渡期的 cursor-agent / cursor-agent.cmd 入口）把范围明确的任务交给 Grok Build，在原会话接续并回读产出。用于 Codex、Antigravity 等宿主向 Grok Build / Cursor Agent 派活、代码审阅、方案比较、隔离实现、纯 Worker 文件交接和运行验收。Grok Bot 收发使用 grok-bot。
---

# Grok Build 接入 grok-build

查询 Bot 会话或收发 Bot 消息时使用 `grok-bot`；本技能处理独立 Build CLI 任务。


## 选择入口

核对命令的实际路径、`--version` 和本机 `--help`。调用独立的 `grok` 可执行文件（统一版 2.x 或 1.x 稳定渠道）；当本机仍处于旧 `cursor-agent` 过渡期且未切换 `--channel grok` 时，兼容调用 `cursor-agent`（Windows PowerShell 5.1 策略受限时直接调用 `cursor-agent.cmd`）。安装、渠道、模型和登录属于不同状态。稳定渠道可用版本以 `grok update --check` 或本机 `update --help` 的实际回执为准。

适用本机登录时沿现有宿主身份调用，不复制或暴露令牌。按用户指定的工具、模型或账户额度派活。认证、访问拒绝或连网失败时按三层顺序排查：先查 `whoami` 排除离线受限沙箱及自动审批额度拦截，再查系统及第三方防火墙与安全软件（拦截日志与文件/进程保护），最后核账号登录态。

## 派活与接续

交给 Grok Build 一个有独立价值的工作包，写清目标、获准输入、工作目录、文件范围、预期产物、验收和停止条件。审阅与问答保持只读范围；需要写盘且已获授权时，使用独立工作树或隔离副本，限定允许写入的路径。以实际工具权限和环境隔离核对访问边界，不把 `--mode ask` 或目录变量当成文件系统隔离。

为任务绑定名称、工作目录和服务返回的会话 ID。首次启动时可生成 UUID 或记录返回的 `session_id`；收到后续任务时，先读原任务结果和未完成事项，确认原进程已结束后再在原工作目录用 `--resume <session-id>` 接续，避免并行写入。作为纯 CLI Worker 承接大产出或多轮任务时，可要求把结果落盘到指定文件，并在固定交接文件末尾**只追加不覆盖**写入带北京时间、方向、任务 ID、`session_id` 和产物路径的回执，由当前宿主读回核验。

- [Grok Build Headless 调用、2.x 升级与排障](references/headless.md)
- [Cursor Agent CLI 兼容调用与 Windows 回执](references/cursor-agent-compat.md)

## 验收与巡检

分别查调用是否受理、进程是否结束、实际产物是否落盘、独立验收是否通过。回读退出码、结构化终止事件（如 `streaming-json` / `json` 终态字段）和文件差异；退出码为 0 也可能配有取消或错误事件。提供会话 ID、实际文件入口和当前宿主亲自核对的验证结果。

定时巡检沿任务记录读取已登记会话、进程和产物。只有权限、配额或其他阻塞出现变化，或有新交付、需要决定的下一步时才汇报。配额达上限时保留可接续任务与已有产出，后续复跑按额度与授权判断。

使用说明：[中文](references/README_zh.md) · [English](references/README.md)
