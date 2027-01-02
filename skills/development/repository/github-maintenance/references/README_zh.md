# GitHub 仓库维护

github-summary 获取变化与来源，github-maintenance 接手已授权的代码、测试、配置、构建和文档修复，以及分支、PR 和 Issue 收尾。每天复用同一轮清单，Maintenance 使用包内收尾规则，返回逐项实际结果。

已有汇总直接接回，写入前只补核对象的新状态。没有新提交时仍核对存量未完项。只读请求给预览。安装完整技能包后使用 [技能入口](../SKILL.md)，目录整理参考 [文档专项](docs-maintenance.md)。

需要逐对象清单、持久断点与失败接续时，使用 [稳定读取与断点](stable-read.md) 中的随包 `maintenance_scan.py`。依赖 Python 3.10+ 和已登录的 GitHub CLI；配置明确仓库、身份和排除项，导入旧成功回执，相同窗口只补失败读取。该入口仅发 GET，不提供真实清理动作，也不修改定时配置。

分支去向、在途稿和已授权发布接续见[收尾判读](source-closeout.md)。按实际接收分支比较，核干净旧检出是否仍在用，区分候选归档与最终采用；精确核验使用包内规则及现有GitHub工具或CLI，不依赖另装清理技能。

完整采用Maintenance后可由本收尾流程处理旧称github-cleanup的请求；文案不注册宿主级别名，也不自动停用现装Cleanup。旧调用方及发现入口按另行明确的采用范围迁移，保留恢复副本，其他清理工具不受影响。

实际收尾接收器可调用 `maintenance_runtime.classify_source_branch` 保留精确PR、实际在用及已执行证据，再用 `closeout_coverage` 或 `python scripts/maintenance_closeout.py --input REVIEWED.json` 核本地判读结果。见[输入契约](source-closeout.md#本地接收器与完成条件)。读取覆盖与逐项已核处置分开；不能凭仍检出、产品未发布或有一句理由就报维护完成。入口不提供真实动作传输，不改读取断点或定时。
