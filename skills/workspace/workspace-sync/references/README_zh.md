# 工作区同步 workspace-sync

完整安装此技能目录，保留 SKILL.md、agents 和引用文件。使用当前运行器真实的依赖技能入口，不硬编码个人机器路径。

用 $workspace-sync 核对或同步选定工作区资料，沿现有配置、方向、队列和回执接续。

先读[技能正文](../SKILL.md)，按本轮范围选参考。[外置配置](configuration.md)支持原配置与现有回执接续，[配置示例](config.example.yaml)不保存凭据，也不直接运行任务。旧混合配置不要求重写。

workspace-sync 负责空间传输，workspace-maintenance 负责维护统筹，document-sync 负责文档内容，knowledge-update 负责已采用能力。缺某依赖仅挂起受影响流程。定时仍由宿主承载，安装不会创建或切换任务。

## 单独采用与依赖

固定已审来源提交并安装完整叶包，保留元数据、引用、已有脚本和声明。明确试用尚未发布的修订时读取该版已审检出；采用正式版本时使用已核实的release提交，不从main地址推定它已经包含某项修订。

资料同步可单独采用本包及所选路线实际需要的平台/文档依赖。旧模板采用请求现需同一已审来源的完整workspace-maintenance及knowledge-update；保留旧参考跳转，不退回旧混合更新行为。安装不改变现有定时。

已有同批 Docx 观察、回执和资源时，可按[本地批次核验](local-verification.md)用 Python 3.11 及以上版本先检查差异。可选 Git 检查使用完整本地检出。程序不推进同步基线，云端传输另验。
