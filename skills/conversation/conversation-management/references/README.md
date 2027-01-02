# Conversation Management (`conversation-management`)

**English** | [中文](README_zh.md)

Unified entry point for managing conversations across organization, review, archive, resume, closeout, and rule refresh using the active host's native tools.

## When to Use

- Organizing conversation projects, pinned sections, or sidebar groups by purpose, current host identity, and the selected change scope. Equal titles or working-directory strings do not make independent conversations duplicates; moving one selected remote entry does not select every entry on that host.
- Coordinating review, archive, resume, closeout, or rule refresh across threads

## Installation

Install the full skill directory from this repository:

```text
$skill-installer
Please install the full skill package from https://github.com/DreamSoul-AI/knowledge/tree/main/skills/conversation/conversation-management.
```

## Usage

For task completion or a recoverable stage handoff, select `conversation-wrap-up`. It verifies actual delivery, completes authorized remaining actions and records unfinished work.

- Core instructions: [SKILL.md](../SKILL.md)

## References

- [Project and sidebar organization](organization.md)
- [Delegation and handoff conventions](delegation.md)
- [Native host tools reference](native-tools.md)

[Explicit batch operations](explicit-batch.md) use this package alone. Only approved targets may be inspected. Default to a preview, reuse the existing journal for authorized sends, and reconcile unknown outcomes before considering a retry. Pinned selection and scheduled patrols remain in agent-patrol.
