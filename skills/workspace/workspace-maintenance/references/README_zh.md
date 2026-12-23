# 工作区维护 workspace-maintenance

完整安装此技能目录，保留 SKILL.md、agents 和引用文件。使用当前运行器真实的依赖技能入口，不硬编码个人机器路径。

用 $workspace-maintenance 维护已配置工作区，核本轮范围并复用同步与采用记录。

先读[技能正文](../SKILL.md)，按本轮范围选参考。[外置配置](configuration.md)支持原配置与现有回执接续，[配置示例](config.example.yaml)不保存凭据，也不直接运行任务。旧混合配置不要求重写。

workspace-sync 负责空间传输，workspace-maintenance 负责维护统筹，document-sync 负责文档内容，knowledge-update 负责已采用能力。缺某依赖仅挂起受影响流程。定时仍由宿主承载，安装不会创建或切换任务。

## 单独采用与依赖

固定已审来源提交并安装完整叶包，保留元数据、引用、已有脚本和声明。明确试用尚未发布的修订时读取该版已审检出；采用正式版本时使用已核实的release提交，不从main地址推定它已经包含某项修订。

维护实际调用资料同步或能力更新时，准备同一已审来源的完整workspace-sync与knowledge-update，按实际安装入口和本轮授权调用。缺依赖只阻断所选路线。资料同步仍可独立直接使用sync；不创建或切换调度。
