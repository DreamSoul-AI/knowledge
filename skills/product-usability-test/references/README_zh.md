# 产品试用与研究 product-usability-test

[English](README.md) · [技能指令](../SKILL.md)

## 安装与准备

将 [dev 分支的完整目录](https://github.com/DreamSoul-AI/knowledge/tree/dev/skills/product-usability-test) 安装到客户端技能目录。保留[数据采集 Skill](../product-trial-collection/)、[数据分析 Skill](../product-trial-analysis/)、references 及根目录文件，保持相对位置。从旧版升级时，将原根目录 USER.md 中已填写的 Part 1 迁移到采集目录的 USER.md，保留新版 Part 2。

打开安装目录里的 [USER.md](../product-trial-collection/USER.md#part-1)，只填写 Part 1，告诉 AI 你做什么、熟悉哪些领域、希望它怎样解释陌生内容。分析 Skill 会直接读取采集目录中的 Part 1，无需另填。个人填写内容留在本地。

[Part 2](../product-trial-collection/USER.md#part-2) 已配置好 [Uses This](https://usesthis.com/categories/) 角色池。AI 随机抽取职业和访谈，用有来源的工作习惯模拟角色，不预设固定任务。读报告的人与操作产品的角色可以不同。

[Product.md](../product-trial-analysis/Product.md) 已提供 DreamSoul 本地个人智能体的背景。默认仅在形成独立研究结论后用于比较。可指定其他产品背景或跳过对比。

## 调用与交付

使用 `$product-usability-test`，注明产品或资料位置、执行方式、时长和操作权限。

- **全自动（默认）**　从[采集](../product-trial-collection/)连续执行到[分析](../product-trial-analysis/)。开始试用时汇报角色与时长，自由使用后汇报工作路径和困难，独立补测后汇报覆盖与遗漏、交付体验报告并自动继续，分析后汇报结论和建议。两份报告分别保存。
- **分阶段执行**　调用时注明“分阶段执行”。交付体验报告后暂停，回复“继续分析”即可沿用原材料。需要补测时可先提出，补测完成后仍等确认。
- **仅采集**　指定可访问的产品和自由使用时长。角色自由使用结束后，独立补测功能和设置，交付体验报告、覆盖表与产物。若设总时限，未完成项会标明。
- **仅分析**　提供已有资料即可。更新研究时附上历史结论和新增记录。分析会按问题抽查证据与反例，明确哪些结论需要修改。

实际试用依赖 Computer Use 和目标产品权限。随机抽取需要联网，离线时可以提供访谈资料。角色模拟不能代替真人反馈或用于估算市场比例。报告按指定位置、项目约定或独立轮次保存。无法写文件时在会话中分别交付全文。客户端不支持实时消息时，阶段记录随可用回复交付。
