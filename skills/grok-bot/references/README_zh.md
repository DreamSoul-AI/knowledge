# Grok Bot 接入 grok-bot

[English](README.md) | **中文**

通过本机 Grok Bot CLI 或已加载的 MCP 连接查询 Bot、检查会话状态并完成用户明确指定的消息收发。

独立 Build CLI 任务和会话接续使用 `grok-build`。

## 适用场景

- 安装接入或排查本机 Grok Bot CLI / MCP 连接故障
- 执行只读会话检查或用户指定的 Bot 消息收发

## 安装方式

在 Codex 中发送以下指令安装完整技能包：

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/grok-bot 的完整技能包。
```

## 使用入口

- 技能主指令：[SKILL.md](../SKILL.md)

## 参考文档

- [连接配置与排错](connection.md)
- [Windows 本机 Codex 队列](windows-codex-queue.md)
- [任务交接约定](task-handoff.md)
