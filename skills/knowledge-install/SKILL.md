---
name: knowledge-install
description: 在新机器或空目录首次准备 Knowledge 技能，并按权限接入 Workspace 模板；支持正式清单全量或选装，保留已有内容和独立初始化事项。适用于尚无本地 Workspace 或尚未采用这些能力的首次接入，后续更新交给 workspace-sync 和 knowledge-update。
---

# Knowledge 安装 knowledge-install

把首次接入收在一个入口，不要求先有本地 Workspace。先读[中文启动与使用](references/README_zh.md)或[English](references/README.md)，核对宿主、Python、实际技能发现位置、目标工作区和本轮安装选择。技能尚未安装时，从公开 Knowledge 下载完整本技能或让宿主已有的 skill-installer 安装它，再继续同一流程。不能把演练目录当成真实生效位置。

## 固定范围并准备

按用户用途选择通用资料或研发模板，确认目标和已有内容。默认仅安装 workspace-sync、knowledge-update；明确选全量时，以固定正式来源的主要技能清单为准，旧名兼容入口不重复安装。工具、外部平台技能、个人分支、运行时和定时部署分别列出，不把全量技能等同于全环境安装。

使用[首次安装编排](scripts/install.py)先预览，再按已有授权应用。公开 Knowledge 通过 HTTPS 独立取得；Workspace 仅从有权读取的正式来源获取，优先复用已有 GitHub CLI 身份，不复制凭据。一次将引用解析为固定提交，保存完整包清单、持续采用范围 selection（all 或 selected）和回执，同轮复用；没有本地检出时也可取得来源。来源缓存和备份含实际本机及可能的私有材料，留在本机，不随公开包分发。

## 分层接入并回读

首次缺失技能调用现有 skill-installer；模板比较、冲突保全和备份调用正式 knowledge-update，不另写更新算法。已有技能只核对并保留，差异交给更新流程，不盲目覆盖。Workspace 原件、USER 和项目文件保留；遇冲突挂起该层，继续独立的公开安装。没有私有源权限时明确记录 Workspace 未装、原因和恢复入口，不能把可访问 Knowledge 当作 Workspace 已初始化，也不分发未经允许的私有模板正文。

回读选定包的 SKILL、引用和必要脚本，分别报告已安装、原有保留、缺失和失败；同源复跑应不重写已一致文件，可从未完成项接续。再按实际宿主核对发现与重载；文件一致、宿主读取与模型实际执行分开说明。已有 #124 宿主证明只适用于它测过的环境和两项技能，不自动覆盖所有新机器。

独立工具按各自说明准备，账号与资源权限沿使用者已有配置，调度通过宿主和明确目标安排；复制技能不启用定时、私有 Git 同步或组织分发。完成后提供固定来源、实际入口、采用记录、待初始化项及下一步。日后更新使用 workspace-sync 同轮接 knowledge-update，不重复首次初始化。
