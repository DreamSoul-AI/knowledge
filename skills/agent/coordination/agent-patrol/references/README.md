# Agent patrol

Review ongoing agent work, conversations, or long-running tasks within the authorized scope. Check current state, then choose a complete stage that provides useful, verifiable progress.

- Use `agent-patrol` for a review of an existing group of tasks. State the question to resolve and which actions are allowed.
- Patrols continue until the user pauses them by default, using an existing or new native Goal when supported and permitted. Save a checkpoint and wait natively after the first round, when all targets are busy, or when nothing is ready. Recheck assistant-proposed confirmation points against current authorization and actual missing inputs or execution conditions. When both Goal and Heartbeat are in use, start or stop them in the same turn and read back each state separately. If an automatic approval block needs the user's confirmation, report it in the first sentence of that turn's user-facing update.
- Verify actual artifacts, native status, and the record for the same checkpoint.

## Installation and use

Selecting `agent-patrol` through the matching knowledge-install resolves `conversation-management` first. When copying manually, use both complete packages from the same revision as siblings under one skills directory. Once the Agent discovers it, ask it to use `agent-patrol` to review the authorized tasks and advance the next complete stage.

[Skill entry](../SKILL.md) · [Runtime and deduplication](runtime.md) · [Evidence and checkpoints](evidence.md) · [简体中文](README_zh.md)

- [Run a patrol sweep and check coverage](sweep.md): freeze the scope from the register and detect missing or unreadable targets.
- [Code Mode usage and adapter boundaries](code-mode.md): use the bundled JavaScript modules and distinguish reads, sends, and business acceptance.

For the batch coordinator, install the matching complete conversation-management package beside agent-patrol. Load its exports first in Code Mode as shown in [the adapter guide](code-mode.md). Keep existing checkpoints and the same dispatch journal. A missing dependency stops the adapter.
