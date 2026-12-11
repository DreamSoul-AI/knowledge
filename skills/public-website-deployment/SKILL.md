---
name: public-website-deployment
description: "把已有 HTML、静态目录或 ZIP 发布到阿里云 ESA Pages 或 Cloudflare Pages；默认 CLI，支持首次发布、同址更新与子域名绑定，按需处理多来源站点组装、ESA 旧域名迁移和续订检查。"
metadata:
  version: "1.2.0"
---

# 公开网站部署 public-website-deployment

发布已有 HTML、静态目录或 ZIP。先核配置与目标，再准备完整产物、发布回读和验收原网址。
仅绑定域名时直接进域名流程。

## 选择目标并读取配置

- 读当前技能同目录的 CONFIG.md。按[配置与迁移规则](references/configuration.md)核对身份、项目、环境及实际目标。
- 本次明说的平台或地区优先。新配置国内默认 ESA、海外用 Cloudflare。问清值为 ask 时仍缺的目标。
- ESA 默认用 [ESA CLI](references/esa-cli.md)，Cloudflare 默认用 [Wrangler](references/cloudflare-cli.md)。沿用已选的控制台或 GitHub 路线。
- 更新先确认原项目，新建核未占用的名称。只改已指明的配置。工具、登录或权限卡住时先解决原入口。
- 具体路由与发布前检查见[选平台和目标](references/workflow.md#选择目标并读取配置)。

## ESA Demo 组织方式

独立 Demo 用自己的项目和子域名。合集走稳定子路径，更新以当前完整站点为底，保留其他专题与入口。
先定位同名目录和冲突，再按 [ESA](references/esa.md) 或[合集准备](references/multi-source-sites.md)核资源、深层刷新和回退。

## 首次绑定自定义子域名

核明确的域名、项目、生产环境、权威 DNS、已有记录、配额和证书权限。
按 [ESA](references/esa.md#自定义域名与-https) 或 [Cloudflare](references/cloudflare.md#首次绑定自定义子域名)处理。
已有相同绑定直接验收，已有其他用途时保留原入口。域名迁移、旧址跳转和停用走各自流程。

## ESA 迁移与续订

需迁移时先验证新址，再切逐页跳转，保留查询参数和恢复依据。见[旧域名迁移](references/esa-domain-migration.md)。
需续订时分别核计算订阅、站点套餐、费用及授权，区分开启和实际续订。见[续订](references/esa-renewal.md)。

## 共用产物流程

- 检查入口、静态依赖、ZIP 路径、中文资源、深层刷新和必要的重定向。排除个人配置、凭据及日志。
- 遇到服务端或数据库需求，先确认适用的发布范围。多来源站点验证完整产物及各来源版本。
- 更新前保留线上对应的完整快照；合集基于快照合入局部变化。双端复用完整产物，平台差异分别记。
- [产物、身份和单端／双端操作](references/workflow.md#共用产物流程)。

## 共同验收与交付

- 同一项目串行。双端分别回读部署及访客访问；一端卡住时，另一端已授权且独立的操作继续。
- 验原生产网址实际版本、HTTPS、资源、交互、子页刷新和 404。合集核新旧专题、入口及撤掉的路径。
- 结果不明先查平台，再决定重试。仅检查、限时预览和按历史版本恢复分别按约定范围做。
- 给固定网址、项目、环境、版本和实测网络。ESA 短时测试链接须带所需参数及到期信息。
- 完整检查、费用和敏感信息范围见[验收与交付](references/workflow.md#共同验收与交付)。

## 验证状态

[版本 1.2.0 的历史实测与未覆盖项](references/workflow.md#验证状态)。每次实际发布仍回读本次平台和站点。

[中文指南](references/README_zh.md) · [English guide](references/README.md)
