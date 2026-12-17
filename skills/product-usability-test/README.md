# 产品试用 product-usability-test

这套技能由 **[数据采集 Skill](product-trial-collection/)** 和 **[数据分析 Skill](product-trial-analysis/)** 组成。可以先采集再分析，也可以单独运行其中一项。

如需自定义报告，在采集目录把 [读者偏好模板](product-trial-collection/trial-reader-preferences.template.md) 另存为 `trial-reader-preferences.local.md` 并填写。采集和分析共用这份本地偏好。旧版用户只需从原技能目录内的 `USER.md` 复制 Part 1 已填内容。

## 进入子 Skill

| 入口 | 主要工作 | 交付内容 |
| --- | --- | --- |
| [数据采集 Skill](product-trial-collection/) | AI 通过 Computer Use 代入角色自由使用产品，再独立补测遗漏的功能和设置 | 体验报告、覆盖表和实际产物 |
| [数据分析 Skill](product-trial-analysis/) | AI 对照试用记录和产物，分析用户行为、产品价值与设计取舍，核实反例 | 有证据来源的产品研究报告 |

## 已配置的内容

- [试用角色抽取](product-trial-collection/role-sampling.md)　AI 从 Uses This 抽取公开访谈，按受访者的工作习惯模拟工作日。角色由 AI 生成，无需填写。
- [DreamSoul 产品背景](product-trial-analysis/dreamsoul-product-background.md)　已写好 DreamSoul 本地个人智能体的产品背景，仅在分析阶段用于对比，无需填写。

## 执行模式与阶段汇报

**默认全自动**。AI 在开始试用、自由试用结束、独立补测完成、分析完成时分别汇报。补测结束后先交付体验报告，再自动开始分析。最终分别保留体验报告和深度研究报告，方便核对原始证据。

**分阶段执行**。调用时注明“分阶段执行”或“采集完先给我看”。AI 交付体验报告后暂停。回复“继续分析”，即可使用该轮资料分析，无需重新试用。

[查看各阶段汇报内容](SKILL.md#阶段汇报) · [报告保存与交接](SKILL.md#报告保存与交接)

## 安装与调用

安装整个 `product-usability-test` 目录，保留子目录的相对位置。调用 `$product-usability-test` 时指定产品和试用时长。

只需单独运行时，在同一调用中注明“只采集”或“只分析”。采集需要 Computer Use 和相应权限。分析可以直接使用已有资料。

[中文安装与使用说明](references/README_zh.md) · [English guide](references/README.md) · [总入口指令](SKILL.md)
