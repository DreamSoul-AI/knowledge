# 产品试用与研究 product-usability-test

本技能把产品调研分为**试用数据采集**和**产品研究与洞察分析**。安装一次即可连续执行，也可以只采集或只分析已有资料。

## 使用前只需填写 USER.md 的 Part 1

| 文件 | 使用方式 |
| --- | --- |
| [USER.md · Part 1](USER.md) | 使用者填写工作背景、熟悉的领域和希望 AI 讲解陌生内容的方式。报告会据此解释不同领域的发现 |
| [USER.md · Part 2](USER.md) | 已写好角色抽取规则。AI 从 [Uses This](https://usesthis.com/categories/) 抽取公开访谈，根据受访者的工作习惯和常用工具模拟工作日，无需手填 |
| [Product.md](Product.md) | 已写好 DreamSoul 本地个人智能体的产品背景。仅在分析阶段用于产品对比，无需填写 |

## 工作流程

**采集**　AI 通过 Computer Use 实际操作产品。使用者可限定自由试用时间。AI 记录角色的选择、困难、求助、切换工具和返回路径，再单独补测未触达的功能与设置，保留覆盖表和实际产物。

**分析**　AI 对照操作记录与产物，核实反例，解释使用障碍、产品价值和设计取舍，区分实测事实、模拟判断与待验证需求。完整流程交付一份可追溯到原始材料的研究报告。

## 安装与调用

从 [dev 分支](https://github.com/DreamSoul-AI/knowledge/tree/dev/skills/product-usability-test) 安装整个目录，保留根目录文件及 references。调用 `$product-usability-test` 时指定产品、执行方式和可用时间。实际试用要求客户端支持 Computer Use 并有操作权限。仅分析时可直接提供已有资料。

[中文使用说明](references/README_zh.md) · [English guide](references/README.md) · [技能指令](SKILL.md)
