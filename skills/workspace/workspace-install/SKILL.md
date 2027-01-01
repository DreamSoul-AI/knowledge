---
name: workspace-install
description: 第一次准备 Workspace，选择通用或研发模板并接续缺失依赖，复用 knowledge-install 的现有模板和首装流程。适用于空目录或尚无本地 Workspace 的接入；已有工作区同步交 workspace-sync。
---

# 工作区安装 workspace-install

Workspace首装默认最小技能入口为`workspace-maintenance`、`workspace-sync`、`knowledge-update`，首次即覆盖项目检查、资料／模板同步及技能工具更新；显式选装／全装和已有采用记录仍沿原选择，不扩大为默认全量。

只聚焦第一次准备 Workspace。先确认目标、通用／研发类型及已有内容；已有工作区只需同步时使用 workspace-sync。用户同时要求全部 Knowledge 的整套首装时直接交 knowledge-install，不把工作区首次准备默认扩大为全量技能安装。

读取实际可用的 knowledge-install 完整技能，调用其现有模板和首装流程；默认只接 workspace-sync、knowledge-update 两个必要更新入口。若尚未安装，从公开 Knowledge 的同一固定正式版本用宿主已有 skill-installer 补齐完整 `skills/knowledge-install`，无需先有私有 Workspace 检出。具体启动和原命令见[使用说明](references/README_zh.md)，不写第二套模板生成器或安装器。

先预览，再沿本轮授权应用；只要求检查时不写目标。沿原流程固定来源并复用现有 GitHub 身份取得获准模板，保留 USER、项目文件和原技能。无私有源读取权时，明确 Workspace 尚未创建及恢复条件，必要公共依赖仍可安装，不能把公共层成功当作工作区完成。

回读目标规则、模板和实际结果，分别说明 Workspace、必要技能、宿主发现及待初始化项。旧全量与双模板证据按原范围复用，账号、运行时和调度不因此启用。本技能是对 knowledge-install 的薄入口，后续同步仍使用 workspace-sync。
