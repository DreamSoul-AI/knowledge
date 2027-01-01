# 对话管理 conversation-management

[English](README.md) | **中文**

对话能力的统一入口，衔接对话归属与分区整理、回顾、归档、恢复、收尾和规则刷新，按当前宿主实际工具执行。

## 适用场景

- 按用户用途、当前宿主身份和本轮调整对象整理归属、分区与置顶。同名或同 cwd 不足以认定重复；指定一条远程入口归位，不扩大为同主机全部迁移。
- 需要串接回顾、归档、恢复、收尾或规则刷新等对话子能力

## 安装方式

在 Codex 中发送以下指令安装完整技能包：

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/conversation-management 的完整技能包。
```

## 使用入口

需要结束任务或交付阶段断点时，选择 `conversation-wrap-up`，核实际成果、完成已授权尾项并记录未完工作。

- 技能主指令：[SKILL.md](../SKILL.md)

## 参考文档

- [归属与分区整理](organization.md)
- [委派与回报约定](delegation.md)
- [宿主原生工具说明](native-tools.md)

[显式目标批次](explicit-batch.md)使用本包的公共读发模块。只读指定范围，默认预览，获准发送沿用既有派发台账。置顶选集、周期与接续策略留给 agent-patrol。
