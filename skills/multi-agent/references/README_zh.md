# 多 Agent 协作 multi-agent

[English](README.md) | **中文**

按任务依赖组织多个 Agent 分工、验收与接续，支持主调度、共享任务记录的子代理 Swarm 及执行/监理持续协作。

## 适用场景

- 任务需要拆分为多个独立子任务并行推进
- 需要明确唯一写入方、交接口径与验收闭环的多 Agent 协作

## 安装方式

在 Codex 中发送以下指令安装完整技能包：

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/multi-agent 的完整技能包。
```

## 使用入口

- 技能主指令：[SKILL.md](../SKILL.md)
- 制定或修订目标用 goal-setting。同一主对话需要跨回合恢复时用 lifelong。分工、派发与验收仍按本技能。

## 参考文档

- [协作架构与选型](architectures.md)
- [持续执行与监理协作](continuous.md)
- [协作实验协议](experiment-protocol.md)
