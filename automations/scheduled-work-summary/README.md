# scheduled-work-summary

English | [简体中文](README_zh.md)

Run Work Summary over the configured logs, chats, reports, and projects. Deliver verified results, statuses and next steps for the requested period. Create a draft by default. Daily and weekly instances can coexist with distinct reporting windows and destinations.

Weekly is recommended; daily is available for daily reporting. Saturday at 00:00 in Asia/Shanghai is an example. Configure the workweek and recurrence for the operator.

Fill the operator's [configuration](config.example.yaml) and run the [prompt](prompt.md). Configure scheduling with the native scheduler. In Codex, the default is a local Heartbeat. Immediately preview a specific scheduled time with read-only or isolated output and keep the receipt. Preview one fixed daily window and one fixed weekly window. Verify attribution against the source and check that rerunning the same window reuses the existing draft.

Related skill [work-summary](../../skills/work/work-summary/SKILL.md).
