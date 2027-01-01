# Lifelong continuation (lifelong)

**English** | [中文](README_zh.md)

Follow the [skill instructions](../SKILL.md) when the same lead conversation should continue work and verify results across turns. Provide an agreed direction or milestone, acceptance criteria, and a readable Markdown checkpoint. Run the workflow only when asked to start or resume. Treat a status request as read-only.

Continue toward the complete outcome for the current scope. Replan when repeated small steps do not close the critical gap. Reviewing lessons after a pause or cleared goal does not authorize restarting the work or mode.

When asked to finish quickly, reuse still-valid acceptance evidence and limit checks to the current change before delivering the real result. Do not add scaffolding or repeated independent reviews for a small wording change. Retain necessary evidence for external inputs, persistence, installation and external writes; expand verification only for a new failure, change or unresolved risk.

## Installation

Install lifelong together with [goal-setting](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/goal-setting) and [multi-agent](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/multi-agent) in the same skills directory using the host's usual installation procedure. Those public entries also work when you are reading only the standalone lifelong package.

## Resume with the same partner

1. **Check the goal**. This mode requires native Goals and at least one fixed native sub-agent who participates across turns. The lead checks current instructions and the actual goal before reading the [run record](run-record.md). At startup, after a material revision, or when switching milestones, the lead [writes any necessary changes and reads back the goal](codex-continuation.md#目标切换). Confirm the original conversation ID, objective text, and `active` status before starting work under the new goal. Keep the goal for rework within scope. If the goal is missing, check the acceptance evidence and completion receipt.
2. **Check the work**. Match the native sub-agent ID and task key to the artifacts. Verify any existing delivery first. If the partner is working, use `wait_agent` for that turn. Use `followup_task` with the same ID only when the partner is idle, the action has yet to be dispatched, and continuation is authorized. After dispatch, verify that work started and inspect the result. If a required capability is unavailable, save the checkpoint and explain the gap.
3. **Check acceptance**. Use [goal-setting](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/goal-setting/references/README.md) to select or revise objectives and [multi-agent](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/multi-agent/references/README.md) for delegation and independent verification. Finish bounded work once the full deliverable passes. In [reciprocal review](continuous-run.md#交叉验收接续), the lead fixes any rejected contribution of its own and returns it to the same reviewer. Both partners must accept the same complete version.

After acceptance, the lead updates current work, the next objective, and historical evidence in the same record. Reuse an existing Markdown file when suitable. For ongoing work with nothing ready, record the condition for resuming. Stop new assignments when the user pauses. Use Heartbeat or Cron only as an authorized [fallback](codex-continuation.md).

When a separate acceleration review is useful, optionally use `speedup`; keep the fast-request guidance above even when it is not installed. This is not a prerequisite for every task.
