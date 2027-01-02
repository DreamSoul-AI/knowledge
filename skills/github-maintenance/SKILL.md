---
name: github-maintenance
description: 维护指定 GitHub 仓库及本地检出，批量同步、定位代码和配置问题、按项目验证修复、交付 PR，并收尾分支和 Issue。适用于单仓或跨仓维护，文档整理是其中一个专项。
---

# GitHub 仓库维护

读取本轮目标、仓库清单、排除项和允许的动作，再读各仓最新 AGENTS、REPO 及同题在途。目标可以是代码、测试、构建、配置、依赖、文档或仓库状态。沿实际问题选择维护范围，复用已有工具和脚本。

## 一、接回汇总并核对本地状态

每天与 [github-summary](https://github.com/DreamSoul-AI/knowledge/blob/e22c3c42192e57edec429138a44a2390c5e1c8df/skills/github-summary/SKILL.md) 联动。接收同轮仓库与分支范围、固定提交和读取时间、逐对象发现与证据、来源接收证明、已有授权、排除项和覆盖缺口。复用已取得的信息，按依赖和影响排定可执行项，再进行修复及收尾。没有代码推送时，已有分支、Issue、PR 和历史未完项仍需核对。明确只读时给维护预览。

批量 fetch 后固定目标分支提交，优先在本地读取源码、配置和历史。干净、无独有提交的长期分支可快进。在途检出保留，从目标提交建立隔离 worktree。分别记录原工作目录的 HEAD、未提交内容与远端固定版本。

按范围有界并发查询。固定版本副本可复用，局部失败只续做受影响仓库。状态、内容、测试和远端写入各保留回执，不能用请求成功代替实际结果。

需要持久断点和失败接续的 GitHub 对象只读核验时，使用随包 `python scripts/maintenance_scan.py --config CONFIG.json --output TASK_OUTPUT --cutoff ISO_WITH_TIMEZONE --previous-receipt PREVIOUS.json`，按[稳定读取与断点](references/stable-read.md)准备明确仓库和既有回执。首次无基线才用 `--since` 显式初始化。它只发 GET、保存本地逐对象清单，不执行合并、关闭、改名或删除；不能把读取成功当成业务验收完成。相同范围和截止复跑仅补失败读取，保留成功类别的断点；范围或身份不符时停下核对，不清空重扫。真实动作仍沿本技能的逐项授权与收尾流程。

随包同步脚本使用 `node scripts/sync-and-scan.cjs --organization=OWNER --repo-root=LOCAL_REPOS --work-dir=TASK_OUTPUT --repos=repo-a,repo-b --snapshot=full --python=PYTHON_EXECUTABLE`。`full` 导出固定提交的完整仓库文件，代码维护在该副本定位后到隔离 Git worktree 修改。只查文档时用 `--snapshot=docs`。省略仓库清单会扫描组织全部未归档仓库，按本轮范围选用。`--retry-failed` 仅用于同轮接续。脚本复用 Git、GitHub CLI、Node 和 Python 标准库。

## 二、定位问题并完成修复

对照实际源码、调用方、配置、现有测试和使用入口，查清问题能否复现、预期行为及影响范围。保持用户要求的输入输出、兼容性和持久化边界。先处理影响后续工作的依赖，其余独立问题继续推进。

代码修复通过正常入口核验，包含能区分原问题与修复的必要反例。构建、依赖或 CI 问题查实际环境、固定配置、失败作业和生效规则，按改动影响验证。没有当前依据时记录缺口，已有授权内的常规修复直接推进。复用项目现有运行器和测试，不另造通用测试框架，不为维护任务升级整套依赖。

文档和目录迁移按 [文档维护专项](references/docs-maintenance.md) 使用随包映射与应用脚本，核对实际消费者、附件、负责人映射和原始证据字节。平铺布局仅用于项目已确认采用该布局的情况。

## 三、按仓库交付并收尾

按明确文件清单提交，沿各仓目标分支和 PR 流程交付。公开源、个人配置和机器文件的边界沿项目约定。读取精确 PR 头、实际门禁和远端结果，确认已发布、已合、待审或受阻的具体状态。

需要补充信息时只向 github-summary 补取缺失对象，已收到同轮清单时直接接续，避免相互重复调用。经验候选交 learn 或原接收方。涉及分支去向、在途稿、发布或来源清理时，读取[收尾判读](references/source-closeout.md)。分支、PR、Issue 和相关 CI 的处置按该包内专项执行，核对精确合入、在用工作树、恢复依据及写后结果。Workspace 规则采用交 [workspace-sync](https://github.com/DreamSoul-AI/knowledge/blob/e22c3c42192e57edec429138a44a2390c5e1c8df/skills/workspace-sync/SKILL.md)。相关操作使用当前可用的 GitHub 工具或 CLI，保留证据。

用同一轮次、仓库、对象和观察版本接续维护回执，保存预览、已执行、已验证和受阻的实际状态。写入前重读精确对象，已经处理的跳过，版本前进的只补核该项，结果不明先查原回执。独立可做项继续。交付逐仓结果和直接入口，说明实际修复、验证、PR 与目标分支、本地保留内容及未完成项。源代码已提交、PR 已合、软件已发布、机器已安装分别回读。已授权且可独立推进的工作连续完成。

实际收尾接收器用随包 `maintenance_runtime.classify_source_branch` 保留精确已合来源和在用／已执行证据，用 `closeout_coverage` 或 `python scripts/maintenance_closeout.py --input REVIEWED.json` 分别判读取完成与维护完成。输入契约见[收尾判读](references/source-closeout.md#本地接收器与完成条件)。存在未核对象、新版本、仅预览或待执行项时保留具体后续，不按仓名、未发布或仍检出硬写保留，也不因读取无缺口报告维护完成。两个入口均不执行真实清理。

旧请求仍写 `github-cleanup` 时，按本技能的收尾专项理解，不要求另装清理技能。已有清单和回执沿原对象接续。迁移旧安装及定时入口按实际采用范围执行。
