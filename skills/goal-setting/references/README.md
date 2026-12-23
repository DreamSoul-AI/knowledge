# Goal setting (goal-setting)

**English** | [中文](README_zh.md)

Give the lead conversation the agreed long-term direction, scope, existing artifacts, and observed results. The lead selects the next objective, explains why it matters, and identifies acceptance criteria and evidence someone else can verify. Keep the agreed criteria when the deliverable is already clear.

For multi-step work, state the complete outcome and convergence criteria, compare whole-scope, batch, and item-by-item approaches, then select actions. Reuse valid evidence and replan when scope or cost changes materially; keep small edits lightweight.

## Choose the next objective

The [skill instructions](../SKILL.md) use three levels beneath the long-term direction, as needed. For a single deliverable, specifying the outcome and how to check it can be enough.

| Level | Question | Handover example |
| --- | --- | --- |
| Macro | What should the recipient be able to do? | A new operator can recompute a handover summary from original records. |
| Meso | What intermediate result is missing? | Order and item counts match the source at every site. |
| Micro | What can someone verify independently next? | Check whether the calculation detects an order assigned to the wrong site. |

If the total is correct but a site is wrong, add a per-site check and rerun it. Before delegation, use [refinement verification](verification.md) to look for cases where all subgoals pass but the outcome fails. After delivery, verify the result independently against original evidence. The [project plan reference](project-plan.md) shows how to reuse a development, research, or run record.

## When to update native Goals

The lead follows the [native goal procedure](native-goals.md) at startup, when an outcome or criterion changes materially, or when moving to a new milestone. Keep the same goal for rework or a change of method within scope. If the host can only change status, keep the unfinished goal and record the pending revision. Create a successor only after full acceptance, confirmation of completion, and authorization to continue.

Before [delegating](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/multi-agent/references/README.md) under a new goal, read back the original conversation ID, objective text, and `active` status. When using [lifelong](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/lifelong/references/README.md) across turns, check the fixed partner’s work in progress and existing deliverables before continuing with the same native sub-agent ID.

When reading this skill on its own, use the published [lifelong](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/lifelong) and [multi-agent](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/multi-agent) entries for the optional cross-skill references.
