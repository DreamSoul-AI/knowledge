# knowledge 仓库约定



维护可独立安装的技能、指南与工具。各技能保留自身依赖、验证和分发边界。



## 研发入口



- [项目首页](README.md) 维护用途、安装和使用方式。

- [研发文档导航](docs/README.md) 定位现行设计、计划与历史记录。



## 本项目约定与入口



本项目分发可独立安装的 Agent 技能与工具。根入口约束本仓库维护工作，不能通过某个技能的发布把所有 DreamSoul 内部要求隐式传给使用者。



- [英文入口](README.md)、[中文入口](README_zh.md)、[技能目录](skills/)、[工具目录](tools/)、[许可证](LICENSE)

- 每个技能的 SKILL.md、agents 元数据、references 与 scripts 按实际依赖一起维护。教程留在所属技能中，保持中英文说明、安装路径及发布包一致，不能只复制单个指令文件就宣称完成安装

- 修改目标技能前读取其自身说明和引用。保留用户授权、凭据保护、原始记录与错误处理边界，不因调研案例或示例命令自动执行外部操作

- 保持技能可移植，不能新增个人盘符、账号或必须存在的公司私有资料依赖。内部规范链接是维护入口，实际采用仍需核对适用范围和权限

- 验证按目标技能或工具现有能力选择，不虚构全仓统一测试命令。打包时保留长期依赖和许可证，检查包内路径与敏感数据；不自动安装到用户环境或发布

- 日常改动从 `dev` 建短期分支，通过核验后只提 PR 合入 `dev`。`main` 保存已发布版本，按天或按已确认的发布批次合并交付内容，统一开一次 `dev → main` 发布 PR。发布前核对整个批次的差异和检查结果。两条长期分支均通过 PR 更新。

- 任务 PR 合并后同轮自动清理对应远端短分支及已停用的本地短分支。合并收尾先核对已合入的分支头、现有改动与关联工作树，然后删除并回读。保留在用工作树和未确认已合入、替代或放弃的分支。长期分支按下文保留，真实批量清理按本次授权的清单执行。
- 从仓库根运行 `python -B -X utf8 tests/check_repository.py` 检查目录索引、外部测试入口和仓库分发卫生。业务脚本和技能仍按各自说明验证。技能归口见[技能来源与本机变体](docs/Skill%20source%20ownership.md)。



- 个人技能可使用按已确认GitHub username直接命名的长期分支，不加任务前缀。已登记的 `diaoenmao` 是个人长期分支，日常分支清理、PR合并后清理及无活动检查均排除；以后按本人确认登记，不凭分支外观推定。`main/dev` 继续承担通用发布和集成，个人技能不默认合回通用分支。个人分支不改变仓库可见性，业务原文、凭据及真实个人配置不随技能分发。
- 更新时逐项沿已有采用来源选择通用正式版或本人个人分支，并固定提交。个人分支继承的通用文件不代表这些能力已改用个人来源，不用其旧快照替换通用新版。客户端的长期保留登记和GitHub服务端删除保护分别核对；不以文字约定冒充服务端限制。

## 文档规范

本仓文档按 [knowledge 文档规范](<docs/knowledge 文档规范.md>) 维护，涵盖首页、技能和工具说明、中英文命名及分发入口一致性。名称采用清楚的中文用途名和现有小写连字符英文标识，并列时留一个空格；稳定调用 ID 和产品名称保留。具体要求集中在该规范，不在本文件重复维护。

## Workspace 采用记录



- 单项更新：[Workspace 65657c5](https://github.com/DreamSoul-AI/workspace/tree/65657c50cf6d98ac1898ae0183cb9ca98498e0a9)。采用旧对话重读、新对话定位、文档主动补链接、浏览器收尾、飞书专节及 CLI 任务临时目录、共享资源主动检查；保留项目专有约定和原整版基线。共享 data/models 直接复用，仅 artifacts 按仓库隔离，接入示例见 [Workspace 教程](https://github.com/DreamSoul-AI/workspace/blob/main/templates/software-engineering/examples/shared-resources/README.md)。

- 单项更新：[Workspace f01fab8](https://github.com/DreamSoul-AI/workspace/tree/f01fab8598f570a45eca8320e546d636268b700a)。采用通用文档规范及飞书/GitHub 平台章节入口、首次接入默认值和已有选择保留、代码架构设计与代码结构设计并列命名；图表简洁要求随通用规范读取。保留本项目专有约定、既有文档路径及原整版基线。[规范分发副本](https://github.com/DreamSoul-AI/workspace/blob/f01fab8598f570a45eca8320e546d636268b700a/%E6%96%87%E6%A1%A3/%E8%A7%84%E8%8C%83/%E9%80%9A%E7%94%A8/%E9%80%9A%E7%94%A8%E6%96%87%E6%A1%A3%E8%A7%84%E8%8C%83.md)。
- 单项更新：[Workspace 823d496](https://github.com/DreamSoul-AI/workspace/tree/823d4965035899d66a2d57751f1d28fbf934f99a)。采用临时产物与共享入口分工、资料根定位、目录升级检查、双端文档先改本地及面向读者的汇报；源码、测试、项目 docs 与专有约定保留，原整版基线继续沿用。
- 单项更新：[Workspace ea16de5](https://github.com/DreamSoul-AI/workspace/tree/ea16de5eda676aadaeefc1897ce0b83c062de2b6)。采用常规问题直接处理、结合目标和进度主动建议下一步；Knowledge 能力更新沿 [Workspace 教程](https://github.com/DreamSoul-AI/workspace/blob/main/资料/教程和工具/使用教程.md#workspace-与-knowledge-更新) 默认接入，保留通用与个人来源、项目专有约定和原整版基线。
- 单项更新：[Workspace f020aa5](https://github.com/DreamSoul-AI/workspace/tree/f020aa5b6965766f7308fa31b0836e478c9da914)。采用加粗只包文字、所有标点放在外面的统一写法，移除未采用的本机配置默认目录及专门忽略项；配置位置和相应保护沿用项目约定，保留其他规则及原整版基线。
- 单项更新：[Workspace a9da11e](https://github.com/DreamSoul-AI/workspace/tree/a9da11e30412aa3ec52a88cf76150da129b5063b)。文档按用途和目标读者组织正文，补齐独立阅读所需的背景与依据；保留原整版采用基线及项目约定。
- 本轮适用更新：[Workspace 84f9696](https://github.com/DreamSoul-AI/workspace/tree/84f969679eb06b7d742ee7b384c13e371df9d425)。核对并合并当前适用的共用规则，补充新对话项目选择和按场景理解输入的约定，保留项目专有内容、个人配置、现有布局及原整版采用基线。
- 2026年11月29日适用增量：[Workspace 0539f70](https://github.com/DreamSoul-AI/workspace/tree/0539f70a3298fdbde255b9bcb5c9f61cd46cf961)。采用关联资料工作区轻读入口与主任务/临时实验分区短句；核对正式来源的其余适用变化，本仓未维护的共用规范继续沿已有入口读取，未新增规范副本或覆盖项目约定。保留原整版基线、个人配置、业务布局及既有排除。
- 2026年11月30日适用增量：[Workspace a399b6a](https://github.com/DreamSoul-AI/workspace/tree/a399b6a1a042b2fdce26e1af98ccaa6c4b5f429d)。采用按项目及个人入口查询模糊词库、明确纠正后合并去重及保留来源记录的条款；共用规范沿已有入口读取，保留项目专有约定、原整版基线、个人配置和业务代码，不分发个人词条。
- 2026年12月3日适用增量：[Workspace 34604a9](https://github.com/DreamSoul-AI/workspace/tree/34604a98e4a17a4781ed70f4d051176bdc9efb0f)。采用目标模式、Python 环境核对、项目／仓库／个人词库查找与纠正写回规则。共用文档与调研规范沿 Workspace 正式入口读取，保留项目专有约定及原整版采用基线。

## 文档布局与适用范围

研发文档沿 [现有导航](docs/README.md) 按职责定位。`docs/开发 Development/` 保留现行共享资源课题的调研、设计和开发计划入口，历史开发与运行证据分别留在 `docs/开发记录 Development Record/`、`docs/运行记录 Run Record/`。技能与工具的使用资料继续随各自目录维护；不因采用共用条款另套 Search 总目录，也不迁移技能包内容。

本轮按 [Workspace 0f8d1f9](https://github.com/DreamSoul-AI/workspace/tree/0f8d1f9f5664ea817099ba5e52cd1e671f61475d) 局部采用文档目录职责条款，保留其他共用条款的原整版基线及项目专有约定。

- 2026年12月28日适用增量：[Workspace 8439592](https://github.com/DreamSoul-AI/workspace/tree/8439592991174e0c1bab411b7c83f81474b86506)。采用可见个人配置入口与相对链接、私有同步范围保留、本地及远端算力使用边界；仅补已有空白个人模板的可选字段，保留项目专有约定、真实个人配置、原整版基线和其他在途改动。

- 2026年12月30日适用增量：[Workspace 72a4b94](https://github.com/DreamSoul-AI/workspace/tree/72a4b9404524e91be031d806a15e3dc0b701ef40)。采用可见 docs 资料导航、原生工具或显式配置的独立运行态入口与旧基线/游标/恢复依据接续；项目 `.workspace` 不再作为默认或回退写入位置，不整包另造隐藏状态树。保留项目专有布局、个人配置、历史证据及原整版基线；本次仅规则适配，不自动迁移资料或修改调度。
