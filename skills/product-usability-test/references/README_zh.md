# 产品试用 product-usability-test

[English](README.md) · [技能指令](../SKILL.md)

组合两个独立技能：[产品试用采集 product-search](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-search) 负责实测与取证，[产品研究与洞察分析 product-analysis](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-analysis) 负责有据可查的研究判断。分别保留体验报告和研究报告，支持全自动、分阶段、只采集、只分析和续接。

## 安装

请现有技能安装器安装 [完整目录](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-usability-test)，或用已有脚本和实际客户端目录执行：

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/product/product-usability-test --dest <actual-host-skills-directory>
```

保留 SKILL、元数据、references 与根目录资源，安装后核对客户端实际发现与重载。总入口不包含另外两个包。按稳定 ID 在客户端登记或明确提供的位置定位所选完整包，再读取实际 SKILL.md。网页源码链接只用于安装与导航，不作为运行时路径。

## 模式与交付

使用 `$product-usability-test`，注明产品或已有资料、模式、时长、权限和输出位置。

- **全自动（默认）：**需要 `product-search` 与 `product-analysis`。采集并独立补测功能、设置，先保存并交付体验报告，再直接开始分析。两份报告分别保留。
- **分阶段：**先执行 `product-search`。注明分阶段或“采集完先给我看”，交付体验报告后停止，等明确“继续分析”。补测不撤销这个暂停。续接用 `product-analysis` 读取已确认材料，不重新抽人或重跑试用。
- **只采集：**使用 `product-search`，指定自由使用时长或总时限，交付体验报告、覆盖表、产物和未测项。
- **只分析／继续分析：**使用 `product-analysis`，提供已有记录；更新时附历史结论。材料不足会标明，不自行开始新试用。

缺少所选包时，只在已有安装授权内补齐，或说明缺哪个依赖及影响哪个阶段，保留已完成材料。只复制指令文件不等于安装完整技能。

开始试用前汇报角色来源和时间安排，自由使用后汇报路径与困难，独立补测后汇报覆盖与遗漏，分析后汇报结论。自动模式仍先交付体验报告再分析。客户端不支持中途消息时，在最近可用回复中按顺序交付阶段记录；分阶段仍在采集后停止。

## 准备与边界

包内 [角色抽取规则](../role-sampling.md) 从 [Uses This](https://usesthis.com/categories/) 的公开访谈抽取角色，不预设固定任务。读报告的人与模拟操作角色可以不同。[DreamSoul 产品背景](../dreamsoul-product-background.md) 只在形成对目标产品的独立判断后按需比较，也可替换对比对象或跳过。

需要时将 [空白偏好模板](../trial-reader-preferences.template.md) 另存为当前包根目录的 `trial-reader-preferences.local.md`。本次明确偏好优先，阶段间传递实际路径或已确认内容；未填写时用通俗语言。按 [偏好与旧版迁接规则](reader-preferences.md) 保留原件和本地改动；旧 USER.md 只迁已确认旧包内 Part 1 已填报告偏好，不复制身份或账号，旧包范围内以原采集目录为先。填写后的本地文件不进入共用包。

实测需要 Computer Use、目标产品与授权。随机抽取需要联网，无法联网时可提供访谈或角色。没有操作能力就说明阻塞，不以文字模拟冒充实测。模拟行为不能估算真实用户比例。额外付费、发送、删除和权限变更沿适用授权核对，全自动不扩大权限，不自动发布。

报告按指定位置、项目输出或独立轮次保存，不写入安装目录，保留版本与证据链接。无法写文件时，在会话中分别交付完整报告。详见 [报告保存与交接](report-handoff.md)。
