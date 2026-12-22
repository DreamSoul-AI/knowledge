# scheduled-learning

English | [简体中文](README_zh.md)

Run the adopted [learn](../../skills/learn/SKILL.md) against configured or explicitly handed-off incremental sources. Deduplicate into existing canonical topics and the current status entry. Vocabulary accepts explicit corrections only, preserving project-specific terms and evidence for cross-project personal use.

When [scheduled lexicon maintenance](../scheduled-lexicon/README.md) handles the same scope, set `vocabulary.mode` to `external`. Scheduled learning then reads verified dictionary receipts or hands off candidate entries. Existing standalone deployments can keep inline handling.

## Use

- Read the [prompt](prompt.md) and supply a local [configuration](config.example.yaml). An Agent interprets the configuration; there is no standalone parser or background service.
- Supply sources, receiver, state, business timezone and adopted learn location. Paths resolve against the configuration; project paths resolve against project_root. Keep personal identities, dictionaries, chats and machine paths out of shared definitions.
- Preview is the default and scheduling is disabled. Updates require allowed targets and actions. Preserve successful coverage and pending items; read an existing deployment before changing it. Enabling a schedule does not authorize external feedback, synchronization or source cleanup.
- Choose frequency, time, timezone and hosting location separately through the actual scheduler. Use [conversation-refresh](../../skills/conversation-refresh/SKILL.md) when adopted rules need refreshing; editing a prompt does not refresh other chats.

Short invocation:

```text
Read <Knowledge checkout>/automations/scheduled-learning/prompt.md and
<actual configuration>. Preview the explicitly requested window now,
returning topic changes, decisions and receipts. Do not change scheduling.
```

Natural-day reporting derives the previous day and fixed cutoff from the scheduled trigger and business timezone; delay does not shift them. An explicit manual date/window overrides this run only. Manual previews do not advance production state. Keep business attribution, coverage and actual update time distinct, continuing late and unfinished material.

## Validation

The first distribution reuses learn's isolated intake evidence. Two configured scenarios verified delayed natural-day attribution, a read-only manual window, explicit corrections written only to an authorized project target, a personal-dictionary candidate and exclusion of an Agent guess. This does not establish live scheduled triggering, real vocabulary writes or platform synchronization. No skill installation or deployed-task change is included.

Follow learn for project-local Issue intake: append related Issues across all states before creating new ones; central runs inspect source body/comment increments and existing documents. No mandatory per-project folder, deletion or migration follows. Return repository/permanent URL or exact fallback path and submission state; central receipt, Git push and release are separate.
