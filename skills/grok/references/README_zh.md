# Grok

[English](README.md) | **中文**

本包作为历史兼容入口保留，供已有安装接续。新工作按用途选择 `grok-bot` 处理 Bot 会话，或选择 `grok-build` 处理独立 Build 任务。

统一接入 Grok Bot 与独立 Grok Build CLI，按场景选择 Bot 会话回读/收发或 Grok Build 隔离任务派发与验收。

## 适用场景

- 需要回读或发送 Grok Bot 消息
- 需要通过独立 Grok Build CLI 派发任务、续跑会话并验收产物

## 安装方式

在 Codex 中发送以下指令安装完整技能包：

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/grok 的完整技能包。
```

## 使用入口

- 技能主指令：[SKILL.md](../SKILL.md)
