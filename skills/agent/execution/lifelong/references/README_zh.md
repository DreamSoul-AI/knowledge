# 永生模式 lifelong

[English](README.md) | **中文**

需要同一主对话跨回合推进和验收时，按[主指令](../SKILL.md)启动。准备用户确认的长期方向或里程碑、通过条件和可回读的 Markdown 检查点。只有收到启动或恢复要求才执行。查询进度时只读现状。

连续接续服务本轮完整成果；重复小步未缩小关键差距时先重规划。用户暂停或清除目标后，复盘交接不恢复原业务或模式。

明确要求快速完成时，复用仍适用的验收结果，按本次变化缩小检查范围，直接推进到真实交付。纯文案不新增脚手架或重复独审，外部输入、持久化、安装和外部写入保留必要实证；只有新失败、变更或剩余风险才扩大验证。

## 安装

按当前宿主的安装方式，把 lifelong、[goal-setting](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/goal-setting) 和 [multi-agent](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/multi-agent) 装在同一技能目录。只打开 lifelong 独立包时，也可从这两个正式入口读取配套技能。

## 接回原任务和固定搭档

1. **查目标**。本模式需要原生 Goals 和至少一名持续参与的固定原生子代理。主对话先查最新指令和实际目标，再读[运行记录](run-record.md)。首次设定、实质修订或更换里程碑时，主对话按[目标切换](codex-continuation.md#目标切换)写入必要变更，回读确认原对话、目标正文和 `active` 状态后再按新目标开工。原范围内返工沿用原目标。查询不到目标时，先查验收依据和完成回执。
2. **查工作**。用原生子代理 ID、工作键和产物核对进度。已交付就先验收，在途用 `wait_agent` 等原回合。确认原搭档空闲、本次动作尚未投递且获准继续时，才用 `followup_task` 续派给同一 ID。投递后再查实际开工和产物。原生能力不可用时保留断点，说明缺口。
3. **查验收**。用 [goal-setting](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/goal-setting/references/README_zh.md) 选择或修订下一目标，用 [multi-agent](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/multi-agent/references/README_zh.md) 分工和独立复验。有限任务整体验收通过后收束。采用[交叉验收](continuous-run.md#交叉验收接续)时，主对话收到退回也要亲自修正并交原搭档复验，双方都确认同一版整体通过才可签收。

验收后由主对话更新同一份记录，写清当前工作、下一目标和历史证据。已有合适的 Markdown 就复用。长期工作暂无可执行事项时，记下恢复条件。用户暂停时停止新派工。Heartbeat 和 Cron 仅按既有授权用于[接续与兜底](codex-continuation.md)。

需要单独梳理加快路径时可按需调用 `speedup`；未安装仍沿上述快速请求处理，不作为每个任务的前置条件。
