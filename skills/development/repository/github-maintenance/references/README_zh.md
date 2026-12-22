# GitHub 仓库维护

github-summary 获取变化与来源，github-maintenance 接手已授权的代码、测试、配置、构建和文档修复，以及分支、PR 和 Issue 收尾。每天复用同一轮清单，Maintenance 按需调用 github-cleanup，返回逐项实际结果。

已有汇总直接接回，写入前只补核对象的新状态。没有新提交时仍核对存量未完项。只读请求给预览。安装完整技能包后使用 [技能入口](../SKILL.md)，目录整理参考 [文档专项](docs-maintenance.md)。

分支去向、在途稿和已授权发布接续见[收尾判读](source-closeout.md)。按实际接收分支比较，核干净旧检出是否仍在用，区分候选归档与最终采用；精确核验继续复用github-cleanup，能力不可用时沿主入口既有CLI回退并保留证据。
