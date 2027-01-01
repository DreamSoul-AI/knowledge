# todo-collection

Use `todo-collection` to reconcile unfinished obligations across the logs, messages, meetings, task systems and conversations you authorize. It produces traceable candidates and coverage gaps for review or handoff.

## Start with a scope

For example: “Collect outstanding items from this week's daily log, its comments and replies, these two meeting notes and the existing task center. Show AI work, human actions and uncertain items separately.” Specify the person and account, source links, date range, output location and existing checkpoint when available. The skill uses each source's available authenticated tool and records unavailable sources as gaps.

Read new or changed material, including comments and replies where configured. Match obligations using evidence and stable identifiers, then compare the existing task center before proposing a new candidate. Preserve explicit owners and dates; leave missing ones unspecified. A finished parent item does not automatically finish every promised deliverable.

## Review the result

The handoff includes each remaining obligation, its evidence, completed and outstanding parts, proposed AI/human/review classification, known-task matches and coverage. An empty list with unread sources still requires follow-up. The result does not start work or create tasks by itself; apply any separately authorized task-center writes through that center's normal workflow.

### Today and all open tasks

If you want two views, set `outputs.today_report` and `outputs.all_report` in your private profile to separate local Markdown paths. The agent links to both files, today first, on manual and scheduled runs and when nothing changed. A single report still works.

Both reports link back to the same place to check off each task. The agent verifies that the open tasks selected for today match across both files, including checkbox-only updates. If a file or link fails verification, the agent marks the last verified pair as stale, identifies any unavailable view and keeps the last good checkpoint. A log refresh alone never advances message or comment checkpoints. The command-line helpers return structured data. They do not publish the reports.

## Use the local helper

Prepare normalized, reviewed input following [the input contract](input-contract.md). From the installed skill directory run:

```text
python scripts/reconcile.py INPUT.json --output RESULT.json
python -m unittest discover -s tests -v
```

The helper reconciles extracted records; source access and semantic extraction happen before this step. Save a successful result with its `next_state`; retain the last good checkpoint for failed or incomplete pages. Coverage, source revision and direct evidence remain part of the handoff.

The optional revisioned withdrawal record suppresses cancelled source evidence without confusing it with completion or an empty page. An explicit daily selection produces a separate `log_handover`; selection alone does not check a log item. Actual progress needs separate evidence and the receiving log's configured interpretation. Existing log edits and unselected items are preserved by its authorized writer. These are local handover suggestions, not log writes or task execution.

Compare new decisions with cached open obligations before handing them over. Retain unaffected deliverables from the same comment, and replay confirmed decisions when resuming an older checkpoint. For assignments, inspect native mention IDs and complete replies before deciding who owes each stage. The [decision contract](input-contract.md#后续决定与既有义务) and [responsibility guidance](message-coverage.md#structured-mentions-and-responsibility) reuse the existing reviewed fields and helpers.

Install this complete package, including `scripts/`, `tests/` and `references/`. [Skill instructions](../SKILL.md) · [中文](README_zh.md).

For separately configured IM, work-message boards, document comments and notifications, use the [message coverage contract](message-coverage.md) and `scripts/prepare_sources.py`. It checks reviewed snapshots, retains source metadata/checkpoints and reports missing or unresolved reads. It performs no live message retrieval, semantic extraction or dispatch. The [synthetic example](message-example.json) deliberately has two unread sources and must not be reported as complete coverage.

Per-user source lists, confirmed semantic references and existing index hints use [source resolution](source-list.md). The local helper resolves explicit aliases only; it does not fetch an index or authenticate/read Base records. Metadata inspection and actual records/obligation extraction have separate scope.

Existing personal-todo-collection-profile/v1 profiles are accepted in memory; use --refer for an explicit preview without editing the user file. Unspecified access remains metadata_only, and referenced paths are not opened. Follow the source-list guide for current instruction/USER/project precedence and private output handling.

Reviewed native system events may retain an explicitly unknown author without becoming obligations; see the narrowly scoped [message contract](message-coverage.md#native-system-events-with-unknown-authors). Normal author, identity, timestamp and page-failure checks remain unchanged.

For first use, see [configuration and continuation](onboarding.md). Inspect existing settings first, recommend a bounded scope, and ask only blocking questions; reuse working profiles.
