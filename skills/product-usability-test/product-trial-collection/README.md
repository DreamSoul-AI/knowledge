# 产品试用数据采集 product-trial-collection

根据角色访谈，使用 Computer Use 自由试用目标产品，独立补测功能和设置，交付体验报告、覆盖表与实际产物。

提供产品入口、可操作范围和试用时长。AI 依据 [角色池规则](role-sampling.md) 模拟工作日，按角色习惯选择下一步。自由使用结束后，单独检查未触达的功能与设置。实际操作需要 Computer Use 权限。

## 使用方式

安装[完整技能包](../)，保持两个子目录的相对位置。调用 `$product-usability-test` 时注明“只采集”，也可以指定本目录的 [SKILL.md](SKILL.md) 单独执行。报告按本目录的 [本地读者偏好](trial-reader-preferences.template.md) 调整。

试用开始、自由使用结束、补测完成时分别汇报。独立调用只交付采集报告。完整流程默认交付后自动进入分析，选择分阶段执行则等你确认。

[返回总入口](../) · [中文使用说明](../references/README_zh.md) · [English guide](../references/README.md)
