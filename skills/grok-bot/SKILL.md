---
name: grok-bot
description: 用本机 Grok Bot CLI 或已加载的 MCP 连接查询 Bot、检查会话及完成用户明确指定的消息收发。适用于安装接入、只读验证及连接故障诊断。
---

# Grok Bot 接入 grok-bot

需要独立 Grok Build CLI 执行和接续工作时使用 `grok-build`；本技能处理 Bot 会话与消息。


先读随包 [接入教程](references/connection.md)。优先复用本次指定或本机配置中已验证有效的 MCP / CLI 入口；入口失效时再回退到标准 `gbot` / `grok-bot` 诊断。

1. **核准目标与身份**：先确认目标 Bot 名称、数字 ID 或 agent UUID 与本机登录账号一致；个人路径、账号和凭据保留在本机配置中。
2. **发送与回读**：向 Bot 发消息时附唯一短标记，只发一次，随后从同一会话回读真实回复确认往返成功；结果不明先回读再决定是否重试。
3. **Windows 反向投递到 Codex**：从 Grok Bot 的 Windows 本机 Shell 向 Codex 对话发消息时，按 [Windows Codex 队列接入](references/windows-codex-queue.md) 执行（走动态定位的本机 `codex.exe queue`，与原生 Windows 不通的 `gbot codex send` socket 路由区分开）。
4. **委派任务接续**：通过 Bot 派发任务并接回文件时，按 [任务交付接续](references/task-handoff.md) 绑定任务号、阶段回执与实际落盘产物验收。
