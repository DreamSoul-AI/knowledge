# 整体收工 work-wrap-up

把明确范围的总结、日志差量、材料归位与同步、留言、未完保全和停止核对接成完整交付。单对话收尾建议仍用conversation-wrap-up，单独盘点仍用work-summary。

## 安装

把完整`skills/work-wrap-up/`复制到支持Agent Skills的技能目录，保留references、scripts和agents。读取[SKILL.md](../SKILL.md)核可用依赖。该包不安装平台客户端、不登录、不建定时或常驻进程。当前具体检出或候选不等于已发布安装，采用时核固定来源版本。

## 使用

“用work-wrap-up收工今天已确认的项目范围。复用已有总结、已同步文档与已发留言，只补增量。公司资料先判断需要上云及实际目录，保留两端改动；不能判的只挂那一份。给未完接手人和本轮停止回读。”

必要依赖按实际路径选用：work-summary、conversation-review、personal-log、document-sync、work-message、conversation-wrap-up。日志、云端、留言或Git不在本轮范围时不调用。workspace-sync仅在需要核路径/配置时选相应模式，不触发无关升级。依赖缺失如实保留待办，不因技能名存在假报已执行。

批次较复杂时参考[运行记录与只读计划](run-record.md)。它保留原业务ID和回执，没有新的任务状态服务。Python脚本只检查JSON并输出下一动作，不联网或写平台。

## 验证边界

本地计划检查和隔离行为场景不能代替飞书、留言板、宿主Goal或进程停止的真实回读。未执行的外部环节保持未执行，不为演示发送业务留言或创建云文档。

接收各分项时，复用 work-summary 对材料身份、范围、截止与缺口的核对，只补实际增量。缺单项原话时保留对应缺口，其他已证成果照常归并；原话和云端分发仍按各自要求与授权处理。
