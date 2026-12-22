# 代码设计 code-design

[English](README.md) | **中文**

设计系统架构或仓库代码结构。从使用者要完成的目标和需要的产物倒推职责与接口，再安排模块、文件、运行方式、测试与存量迁移。

先分别列出代码架构设计和代码结构设计的大纲，保存并回读后再写正文；沿用已有可用大纲，不把事后目录当作先行大纲。

沿同一场景双向核对两份设计。实施或验收发现分歧时，从失败入口反查职责与约束，修订受影响的设计，再把反例及保留行为交给 `development-plan` 复验。

## 适用场景

- 新建模块或重构现有仓库前需要明确架构与文件布局
- 梳理存量改造的接口兼容与迁移步骤
- 实现前可用 [Lean 4](design-method.md#用-lean-验证关键规则) 推演关键规则，比较候选方案。先复用适用的模型，按共同规则集中检查，把反例落到两份设计与后续验收

## 安装方式

在 Codex 中发送以下指令安装完整技能包：

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/code-design 的完整技能包。
```

## 使用入口

- 技能主指令：[SKILL.md](../SKILL.md)

## 参考文档

- [设计方法与边界核对](design-method.md)

可查看一组虚构小例：[代码架构设计](example-architecture.md) · [代码结构设计](example-structure.md)。
