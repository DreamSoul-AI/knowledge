# Conversation maintenance conversation-maintenance

**English** | [中文](README_zh.md)

Inspect the environment, historical relationships and display attachments of selected conversations. A check reports candidates and what should be kept. Execution changes only objects and actions authorized for this run. Periodic maintenance may reconcile sidebar positions across configured workspaces through conversation-management; management owns the native move rules. Project reassignment still needs its own explicit scope.

Install the complete skill from [Knowledge](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/conversation-maintenance). See the [skill](../SKILL.md) for usage and host interfaces. If the host lacks a tool, report the verified results and the actions still pending.

For recurring checks, use the [scheduled conversation maintenance definition](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-conversation-maintenance). Its example is disabled and defaults to check mode. The adopter configures the target scope and scheduler.

Persistent child conversations differ from running-agent lists. Discover the current host read/delete interfaces and verify exact authorization and dependencies before acting. Separate present permission declarations, creation origin and actual policy/OS failures; the examples do not enable missing tools or bypass a refusal. See [native adapters](native-adapters.md).

Read the [sidebar workflow](sidebar-maintenance.md): confirmed purpose or pause/resume decisions plus applicable authorization can trigger a move; idle status cannot. Protect newer manual positions, journal pending actions before calling, reconcile uncertain replies before retrying, and verify non-target order. Moving a sidebar item does not stop/resume business, archive records or change cwd/Git/permissions. Incomplete native sidebar coverage leaves candidates, not invented success.
