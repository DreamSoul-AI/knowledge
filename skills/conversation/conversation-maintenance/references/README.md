# Conversation maintenance conversation-maintenance

**English** | [中文](README_zh.md)

Inspect the environment, historical relationships and display attachments of selected conversations. A check reports candidates and what should be kept. Execution changes only objects and actions authorized for this run. Use conversation-management for sidebar organization, ordering and project membership.

Install the complete skill from [Knowledge](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/conversation-maintenance). See the [skill](../SKILL.md) for usage and host interfaces. If the host lacks a tool, report the verified results and the actions still pending.

For recurring checks, use the [scheduled conversation maintenance definition](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-conversation-maintenance). Its example is disabled and defaults to check mode. The adopter configures the target scope and scheduler.

Persistent child conversations differ from running-agent lists. Discover the current host read/delete interfaces and verify exact authorization and dependencies before acting. Separate present permission declarations, creation origin and actual policy/OS failures; the examples do not enable missing tools or bypass a refusal. See [native adapters](native-adapters.md).
