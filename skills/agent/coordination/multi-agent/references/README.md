# Multi-Agent Collaboration (`multi-agent`)

**English** | [中文](README_zh.md)

Choose how agents divide, verify, and continue work. Options include a lead coordinating several workers, a swarm using shared task records, and ongoing collaboration between an executor and a supervisor.

## When to Use

- Parallelizing complex work across independent subagents
- Assigning one writer per deliverable, agreeing on a version, and identifying an independent reviewer

## Delegate and verify

Start with the [skill instructions](../SKILL.md). The lead verifies independent branches together. When both partners contribute to one delivery, use [reciprocal review](continuous.md#交叉验收4-步闭环). Each partner delivers an artifact and checks the other’s work against original inputs. If a check fails, return the version, counterexample, and expected result. The author fixes the issue and sends the revision to the same reviewer. Both partners must accept the same complete version.

With native Goals, a sub-agent may propose a change. At startup, after a material change to the outcome or criteria, or when switching milestones, the lead [updates the goal as needed](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/goal-setting/references/native-goals.md). Before delegating under the new goal, read back the original conversation ID, objective text, and `active` status. Keep the original goal, owner, and task key for rework within scope.

With [lifelong](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/lifelong/references/README.md), keep the fixed native sub-agent ID. Verify existing work first and use `wait_agent` for a turn in progress. Use `followup_task` only when the partner is idle and the action has yet to be dispatched. `send_message` only delivers a message. Verify that work actually starts and produces a result.

In Codex, always pass `fork_turns: "none"` explicitly when calling `spawn_agent` (omitting it defaults to `"all"` and clones the entire parent transcript into the sub-agent). Name persistent sub-agents by reusable role (such as `executor` or `verifier`), inspect live agents with `list_agents`, and reuse idle role agents via `followup_task` instead of spawning one-off sub-agents per item.

## Optional installation

Use the local files for offline verification. If you need a separate installation from the repository, send the following request in Codex. The repository version may differ from this copy.

```text
$skill-installer
Please install the full skill package from https://github.com/DreamSoul-AI/knowledge/tree/main/skills/agent/coordination/multi-agent.
```

## References

- [Collaboration architectures and selection](architectures.md)
- [Continuous execution and supervision](continuous.md)
- [Collaboration experiment protocol](experiment-protocol.md)

When reading this skill on its own, use the published [goal-setting](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/goal-setting) and [lifelong](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/lifelong) entries for the optional cross-skill references.
