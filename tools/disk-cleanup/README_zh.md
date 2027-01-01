# 磁盘清理 disk-cleanup

[English](README.md) | **中文**

查找产品仓维护的磁盘盘点工具，并在获准时评估限定 MCP 候选。Knowledge 只提供发现入口，完整 Skill 和程序留在产品仓；本目录是说明文档，不是可安装的技能或程序包。

## 一、候选与来源

产品 [PR #16](https://github.com/DreamSoul-AI/disk-cleanup/pull/16)承接固定候选 `6ea591b35d64a9681a39647832009f2f1ecb7d5e`：

- [产品完整 Skill](https://github.com/DreamSoul-AI/disk-cleanup/blob/6ea591b35d64a9681a39647832009f2f1ecb7d5e/skills/disk-cleanup/SKILL.md)
- [MCP 源码启动与调用合同](<https://github.com/DreamSoul-AI/disk-cleanup/blob/6ea591b35d64a9681a39647832009f2f1ecb7d5e/docs/MCP%20使用说明.md>)
- [产品发布页](https://github.com/DreamSoul-AI/disk-cleanup/releases)，后续正式附件与校验摘要以此为准

修复候选已 Ready for review，产品集成仍须按其协作规范取得受影响调用方 Owner 的正式 PR 批准；CI 和隔离协议／wheel 证据不能代替该批准。目前没有官方 MCP Release 包。[原 CLI 源码入口](../../docs/安装与使用.md#磁盘清理-disk-cleanup)继续沿原范围使用，与本候选评估分开。

## 二、沿产品合同评估

1. 先读固定 MCP 说明。源码需 Python 3.10+，原生限定扫描支持 Windows。明确获准 scope ID 和独立报告目录；两者须为已存在、互不重叠的普通绝对目录，避开卷根、目录链接及重解析祖先。宿主注册按用户实际授权处理。
2. 调 `get_capabilities`，查看配置范围、平台和上限。MCP 只公开 `get_capabilities`、`scan_scope`、`read_report`。
3. 发送 `scan_scope` 前生成并保存32位小写十六进制 `operation_id`。扫描读取所选范围，并在状态目录持久化回执，`readOnlyHint` 为 false。工具面没有删除、迁移或命令透传。
4. 同时核对 `operation.status`、`report_status`，再看报告覆盖。历史 `operation.status=complete` 只记录当时扫描完成；只有 `report_status=available` 才确认当前 JSON 报告符合持久绑定。响应丢失时用同一 ID 调 `read_report`；以原参数重复 `scan_scope` 只回历史状态，不重扫。部分覆盖、未知、报告缺失或未核验结果继续保留。另一次扫描应经过明确判断，并另用新 ID。逻辑字节不是已释放空间，`release.status` 保持 `not_run`。

完整命令、结构和恢复细节继续以固定产品说明为准。源码评估、正式包安装、宿主注册各保留实际证据。产品获批发布后，核最终提交、真实附件与摘要，再由获准宿主验证发现和调用。Knowledge 的 `all` 技能安装不安装本候选，也不改宿主配置。
