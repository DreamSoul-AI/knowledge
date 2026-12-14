# Lifelong continuation (lifelong)

**English** | [中文](README_zh.md)

Use this skill when the same lead conversation should continue work and verify results across turns. Provide an agreed direction or milestone, acceptance criteria, and a readable Markdown checkpoint. Finish a bounded task once accepted. For ongoing work with nothing ready, record the condition that would let it resume.

- [Skill instructions](../SKILL.md) cover starting and resuming. Run the workflow only when asked to start or resume.
- [Codex continuation and fallback](codex-continuation.md) covers solo work, a fixed native subagent, and a fixed independent conversation. Goals continues across turns. Heartbeat and Cron depend on host support and permission.
- [Run record](run-record.md) holds current work, the next objective, and accepted evidence. The lead updates the same record after acceptance.

Use goal-setting to formulate or revise objectives, and multi-agent when dividing work or arranging independent verification. Reuse an existing Markdown record when it serves the same purpose.
