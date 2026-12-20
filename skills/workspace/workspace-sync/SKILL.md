---
name: workspace-sync
description: 默认从正式来源拉取并合并目标工作区模板与规则，同轮调用knowledge-update更新已采用能力；也可按配置从飞书云盘拉取资料、核对云端与本地路径，或选择私有 Git 和组织分发。保留定制并回读结果。
---

# 工作区同步 workspace-sync

默认把正式 Workspace 版本应用到指定的本地工作区，同轮检查或更新已采用的 Knowledge 技能。用户说「检查」「看一下」时，只比较并给预览。每条远端或云端路径由本次明确要求或当前运行配置选定。

## 选本轮路径

| 路径 | 什么时候走 |
| --- | --- |
| 本地规则、模板和能力 | 默认。固定 Workspace 来源及版本，按采用记录合并。详细步骤见[模板采用](references/template-adoption.md)。 |
| 组织仓库 | 明确选择或 `github_distribution.enabled` 已启用时，按登记的仓库、目标分支、采用范围和排除项处理。见[发布与逐项验证](references/delivery-verification.md)。 |
| 个人私有 Git | 明确选择或 `private_git.enabled` 已启用时，按资料清单和目标推送。见[私有 Git 同步](references/private-git.md)。 |
| 云盘下载 | 明确选择或 `drive_download.enabled` 已启用时，检查新旧目录、配对和成功回执，按队列更新本地。见[云盘资料接收](references/drive-download.md)。 |
| 路径对照 | 要核对云端和本地归位或继续之前的归位时，先按对象比较两端路径和写入方向。见[工作区路径对照](references/workspace-paths.md)。 |

## 比较、应用和验证

1. 读当前工作区的 AGENTS、REPO 和采用记录。列出目标、正式来源、固定版本和实际采用范围。
2. 对照旧模板、项目现稿和新模板，保留项目专用规则、个人配置及并行修改。用同样的模式、固定来源和授权，同轮调用一次 [knowledge-update](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/knowledge-update/SKILL.md)。目标路径冲突先定位到具体文件，其他文件与路径继续处理。
3. 已授权的更新直接做到读回。飞书下载只写本地，路径对照按所选方向写。正文配对交 `document-sync`，保护在改稿及上一次成功基线。组织分发逐仓核对现有 PR，复用同范围 PR。
4. 从实际目标确认落盘、安装发现、实际调用及远端状态。同一来源复跑应无新改动。先在对话里说明整体是否对齐、本轮是否结束、用户是否需要操作。常规成功项可合并。对缺件、冲突或保留两版的文件，分条写出名称和位置、具体差异、影响及下一步。需要用户选择时，直接列出要选的内容。链接就近附在对应项后，不能只报数量让用户打开汇总文件找答案。
