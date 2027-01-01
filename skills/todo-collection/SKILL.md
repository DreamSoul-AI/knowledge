---
name: todo-collection
description: Collect and reconcile outstanding obligations from authorized logs, messages and replies, meeting actions, tasks, and conversations. Produce traceable AI, human, or review candidates with coverage and incremental checkpoints.
---

# 待办收集 todo-collection

Collect obligations without maintaining the daily log's date, formatting, archive, or checkboxes. Those belong to the existing log workflow. Collection does not authorize execution, task creation, publication, or decisions on the user's behalf.

For first use or incomplete configuration, follow [onboarding](references/onboarding.md): inspect existing settings, recommend a bounded purpose/source/output, and ask only blocking questions. Reuse valid existing profiles without a questionnaire.

## Read the configured scope

For a user-maintained source list, semantic aliases/references and an existing index entrance, read [source resolution](references/source-list.md). Resolve only explicit configured targets; a candidate Base may be metadata-only, and neither aliases nor a URL authorize record reads or dispatch.

Read project rules and the user's source configuration. Confirm the person, account, permitted resources, date range, existing task center, and local checkpoint. Keep private and team scopes separate. Use the available source-specific skill/API/CLI and its authentication rules; missing access is a coverage gap, not permission to switch identity, scrape a different surface, or read unrelated conversations.

For each configured source, read new and changed material since the last successful position. Logs and work messages include body, comments, and comment replies. Meetings include explicit decisions and action items; do not invent owners or deadlines. Tasks include current status; conversations are limited to the authorized threads and messages. Paginate completely. Revisions changing during a read require a consistent reread or an explicit gap. A successful document body read does not prove comments were covered.

Report IM conversations, work-message boards, document comments and notifications as separate configured channels. Keep the permitted account, object and time range explicit. Notifications locate an original object; they do not prove it was read or establish an obligation. Read the original through its authorized source adapter, retaining message IDs, sender, reply relation, direct reference and creation/modification times. Search with no hits is not a full source read. Sharing a document, another person's TODO or mentioning someone is not automatically the user's assignment; inspect the current assignment and distinct delivery stages.

## Identify the outstanding obligation

Keep each independent deliverable separate from progress toward it. Watching an interview recording does not decide a second interview. Answering three questions does not deliver the promised communication process. A parent checkbox or a source saying "done" does not complete unrelated child obligations.

Record source object/block/comment/reply or message identifiers, current revision, evidence link, time, the requested deliverable, completed part, outstanding part, and identity basis. Merge across sources only with explicit shared identifiers or verified evidence of the same obligation; similar titles alone remain separate review candidates. Preserve every contributing source reference. Read the current task center before proposing a new candidate; existing ready/in-progress tasks receive additional evidence, completed obligations are not reassigned. Explicitly authorized reopening must be distinguished from a late comment.

Classify the outstanding part as AI work, a human review/decision/action, or unresolved review. Example: "recording watched; second interview undecided" remains human. Do not turn a proposal, meeting idea, or incoming content into execution authorization. Follow-ups requiring the user go through the existing authorized question/Planner route, once per stable question.

Use the user's configured obligation signals. Ordinary feedback, proposals, historical meeting text, or an Issue's author alone do not establish a current personal obligation. When the user explicitly excludes a closed discussion despite an API reporting unresolved, preserve both facts and the exclusion basis; do not change the remote discussion status. Keep the original Issue's owner and status. An unreachable center is a coverage gap, not proof that its old work is new work.

Distinguish explicit withdrawal/cancellation from completion, not selected today, an unchanged page, and a failed read. Withdraw only the identified source evidence; check whether other sources still support the obligation. Keep a revisioned withdrawal in the checkpoint so retries do not restore it. A later reopening requires explicit new evidence. Never infer cancellation from absence or encode it as completed=true.

On every increment, compare new meeting decisions, replies and user corrections with the outstanding obligations already in the checkpoint. Resolve the exact obligation and affected source support before applying a cancellation, replacement, narrower scope or handoff. One comment may support several deliverables: retire only the affected one and retain the others. Save the decision evidence with the updated observation and successful checkpoint. When resuming an older checkpoint, replay the later confirmed decisions before presenting its cached candidates. See [decision reconciliation](references/input-contract.md#后续决定与既有义务).

For structured mentions, retain the native person ID and its surrounding action and reply relation before rendering plain text. Match identities through the configured account mapping, then distinguish author, quoted/notified person, explicit executor and any separate review or final delivery stage. A handoff completes only the handoff obligation unless the evidence also releases the original responsibility. Leave unresolved ownership for review. See [responsibility extraction](references/message-coverage.md#structured-mentions-and-responsibility).

## Reconcile and hand over

For deterministic incremental reconciliation, read [the input contract](references/input-contract.md) and run `python scripts/reconcile.py INPUT.json --output RESULT.json`. Input is a normalized, reviewed extraction, not arbitrary source text and not an authenticated API response. The helper does not fetch sources, infer semantics, contact a task center, or publish tasks. It emits non-executable candidates, known-task matches, suppressed completed items, coverage gaps, and `next_state`.

Review the result against the cited evidence. Persist `next_state` only alongside a successfully saved result. Keep the last good checkpoint for failed/stale/incomplete pages; do not skip the gap. Stable candidate IDs support retries and cross-source upserts; they are not task IDs or proof that delivery occurred. Before any separately authorized center write, recheck current task/version and authorization; resolve unknown write outcomes before retrying. The helper's candidate cache is not a second task authority.

For configured message snapshots, [the message coverage contract](references/message-coverage.md) describes `scripts/prepare_sources.py`. It composes reviewed source-specific extraction with the same reconciler, preserves channel metadata and successful page positions, and makes omitted/unresolved reads visible. It does not fetch private messages, infer ownership or authenticate the supplied account. Real source pagination, identity and extraction must be checked with the existing source-specific skill/API/CLI before supplying these snapshots. A deletion or inaccessible original is not completion or cancellation.

Report changed obligations, required human actions, matched existing tasks, and sources/components not covered, with direct evidence and the last successful position. An empty candidate list with gaps is not "nothing left to do". Hand catalog/index changes to its existing owner; do not modify another skill or shared index as part of collection.

When the user reviews a daily selection, record it separately from source candidates and actual progress. Interpret preview symbols using that user's configuration: a tick selecting work for today is not evidence it was done. The optional `selection` input produces a non-executable `log_handover`, matched by matter/obligation identity. Selection alone leaves new log items unchecked and preserves existing progress. Actual progress requires its own evidence and is interpreted by the receiving log's configured checkbox rules; it does not prove the entire obligation completed. Unselected candidates remain in the collection and do not authorize removing existing log items.

Before a separately authorized log merge, give its existing writer the selected identities, source references, selection basis and distinct progress basis. Resolve work/private destinations from configuration, reuse existing items and add evidence, and re-read the latest target to retain concurrent text, placement, classification and checkbox edits. Similar projects with different deliverables remain separate. Verify the actual business-tree position, title, emphasis, links and unrelated blocks after writing. The helper never writes a log, resets an existing checkbox or chooses a destination.

Validate locally with `python -m unittest discover -s tests -v` from this skill directory. Fixtures are synthetic. This does not validate real source access, semantic extraction, task-center writes, or platform installation.

## Paired daily reports

If the user configures two local reports (for example, `outputs.today_report` and `outputs.all_report`), resolve both paths against the configured workspace. Use distinct files. Start manual, scheduled and no-change receipts with two clickable local Markdown links in the user's order, by default today first and all open tasks second. Keep single-report workflows unchanged.

Build both views from the same authorized working day and source revision. Link the reports to each other and each item to its original, single place to mark completion. Match by stable obligation or source IDs. Today's open IDs must exactly equal the IDs selected for today among all open items. Include each open item once in the full view. Keep completed items, unaccepted candidates and private scopes separate. Recheck selection and completion even when no new tasks arrived.

Before accepting a checkpoint, stage and verify both files, then read back the saved pair and resolve both receipt links and both cross-links. If either write or check fails, keep or restore the last consistent pair without overwriting concurrent edits. Label any retained pair as stale. If no prior file exists, state which view is missing. Never claim success or link to a missing file. Keep the last good checkpoint and retry the gap against a consistent revision. Advance only sources actually covered. A log refresh cannot advance message or comment cursors. The reporting agent handles file delivery independently of the JSON helpers.
