# 永生模式 lifelong

[English](README.md) | **中文**

需要让同一个主对话跨回合推进和验收时使用。输入是用户确认的长期方向或阶段目标、通过条件，以及一份可回读的 Markdown 记录。有限任务达到验收即收束。长期工作暂时无可推进事项时，把恢复条件写进记录。

- [主指令](../SKILL.md)说明怎样开始或接续。只有收到启动或恢复要求才执行。
- [Codex 接续与兜底](codex-continuation.md)说明如何用 Goals 接回同一主对话，以及通过原生 wait_agent 和 followup_task 让同一名子代理持续交付。心跳和 Cron 仅按既有授权兜底。
- [运行记录](run-record.md)保存当前工作、下一目标和已验收证据。验收后由主对话更新同一份记录。

需要制定或修正目标时使用 goal-setting。需要分工与独立验收时使用 multi-agent。可从已有的 Markdown 开始，无需另外建记录。
