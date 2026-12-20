# GitHub 汇总工作细则

先按 [主入口](../SKILL.md) 确定范围，再按本细则执行。

## 1. 范围、规范与默认流程

- 确定目标仓库、分支、本地来源、接收目录及允许动作；先读相关 `AGENTS.md`、`REPO.md`、外部规范（见 [外部规范接口](curation.md#三外部规范接口)）与接收区已有条目。区分汇总工作区与经验最终接收仓库。
- 开始前用具体动作交代范围与影响（读哪些来源、写到哪里、候选交给哪个正式写入方、维护交给哪个执行方）；已授权的直接沿用，缺修改授权的步骤先给可审阅建议。

| 步骤 | 主要产出 | 写入位置 |
| --- | --- | --- |
| 1. 明确范围和规范 | 来源、适用要求、允许动作 | 本轮范围记录 |
| 2. 盘点并固定版本 | 来源清单、提交、覆盖缺口 | 本轮来源记录 |
| 3. 接收原文并归并经验 | 原文、索引、经验候选 | 已确认的本地接收位置 |
| 4. 检查仓库状态 | Actions、PR、分支、导航发现 | 本轮检查记录 |
| 5. 展示结果和建议 | 实际变化、问题、下一步 | 本轮报告 |
| 6. 交接维护 | 同轮发现、已有授权和来源依据 | github-maintenance 的维护清单 |

## 2. 定时增量、Issues 与按事件发现推送

- 定时运行复用同一技能（共用部署见 [定时定义](https://github.com/DreamSoul-AI/knowledge/blob/67999b761c5f5326024607b498f4bfc2fe6a6411/automations/scheduled-github-summary/README_zh.md)）：固定业务时区截止点，从上次成功游标补增量；分页或权限缺口保留旧游标，其余范围继续。
- **Issues / PR 收件**：独立读取变化的 Issue/PR 正文与评论（注意区分 PR 与 Issue，按仓库/类型/编号去重），经验候选转交 [learn](https://github.com/DreamSoul-AI/knowledge/blob/67999b761c5f5326024607b498f4bfc2fe6a6411/skills/learn/SKILL.md) 或原写入方。
- **按事件查推送**：优先用只读活动接口 `GET /repos/{owner}/{repo}/activity`（[文档](https://docs.github.com/en/rest/repos/repos?apiVersion=2026-03-10#list-repository-activities)）按 `pushed_at` 过滤本窗，记事件 ID、ref 和 `before/after` 完整 SHA，再对比 `before/after` 提交（[对比接口](https://docs.github.com/en/rest/commits/commits?apiVersion=2022-11-28#compare-two-commits)），跨分支按提交 SHA 去重；强推、新建或截断页单独说明缺口。

## 3. 盘点、完整接收与经验归并（步骤 2—3）

- **大范围并行**：独立仓库较多时按不重叠仓库组派 sub-agent 并行盘点（共享时间窗、基线与规范），主代理汇总去重并由单一写入方更新统一索引和正式 Learnings，详见 [并行盘点](curation.md#并行盘点与交接)。
- **固定版本与本地 worktree**：按 [经验汇总规范](curation.md) 先固定各分支顶端 SHA；本地先枚举所选仓库的全部登记 worktree 检查未提交/忽略的经验原文（默认排除普通 `.tmp`/`tmp`/`temp`，但不漏登记在其中的独立 worktree）。可复用 [接收脚本](../scripts/github_summary.py) 的 `collect` / `ingest` / `restore` / `check-cleanup`，详见 [脚本与接续](curation.md#六脚本与接续)。
- **先存原文再归并**：为每条来源保留仓库、分支、完整 SHA、路径与内容哈希；先合并完全相同原文，再按「问题、有效做法、适用条件、证据、未验证项」归并语义重复（保留不同方案与反例），重跑复用同一来源版本。采用状态回读正式文件核实，同时检查 README/索引断链。模板规则更新交给 `workspace-sync`。

## 4. 检查仓库状态与展示汇报（步骤 4—5）

- 按 [仓库检查](curation.md#七仓库状态和外部规范检查) 与 [Actions 核对](curation.md#二actions-和-cicd) 核查 workflow 文件、Actions 启用开关、新增运行耗时与计费（缺计费依据标未知，不填 0）、PR/Issues/分支状态。
- **汇报结构**：开头先给简洁总览（统计范围、合并分支/PR/提交数、Actions 用量与计费、经验收获、需人处理事项），后文按仓库与经验主题展开，附直接入口链接；只展开影响理解或决策的问题，无变化仓库合并简述。

## 5. 同轮交接维护（步骤 6）

- 将同一轮的范围、固定版本、读取时间、问题及证据、已有授权、排除项和覆盖缺口交给 [github-maintenance](https://github.com/DreamSoul-AI/knowledge/blob/e22c3c42192e57edec429138a44a2390c5e1c8df/skills/github-maintenance/SKILL.md)。已配置维护的日常运行继续完成授权范围内的工作，逐项结果回填同轮报告。维护复用本轮来源，仅在写入前补核变化对象。
- `check-cleanup` 继续提供只读资格证据。来源清理和接收方完成项的实际操作由维护方按[原接收前提](curation.md#四清理和完成项收尾)执行。原本只读的任务给维护预览，未读或有冲突的对象保留具体缺口，独立可做项继续。

使用说明：[中文](README_zh.md) · [English](README.md)
