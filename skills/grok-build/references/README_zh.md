# Grok Build 接入 grok-build

[English](README.md) | **中文**

通过独立 Grok Build CLI（`grok`，兼容原已合并的 `cursor-agent` / `cursor-agent.cmd` 过渡入口）把范围明确的任务交给 Grok Build，在原会话接续并由当前宿主回读与独立验收。

Bot 会话与消息使用 `grok-bot`。

## 适用场景

- 从 Codex、Antigravity 等宿主向 Grok Build / Cursor Agent 派发代码审阅、方案比较、隔离实现或纯 Worker 批处理任务
- 在原工作目录通过 `--resume` 接续会话，并核验退出码、结构化回执与真实文件差异
- 处理旧版 `grok`（1.x）、`cursor-agent` 与统一版 Grok Build CLI 2.x 的渠道升级/回退，以及 Windows 沙箱与防火墙/安全软件三层排障

## 安装方式

在 Codex 中发送以下指令安装完整技能包：

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/grok-build 的完整技能包。
```

## 使用入口

- 技能主指令：[SKILL.md](../SKILL.md)

## 参考文档

- [Headless 调用、2.x 升级与 Windows 排障](headless.md)
- [Cursor Agent CLI 兼容调用与 Windows 回执](cursor-agent-compat.md)
