# conversation-resume

Reconnect interrupted work to its existing context. Inspect the current request, verified stop reason, recent relevant turns and necessary artifacts before choosing a short continuation, a changed requirement, a clarification or no resume action.

## 1. Use

Invoke `$conversation-resume`. When migrating an installation named `resume-interrupted-chat`, preserve personal changes before switching the complete directory, and retain only one discoverable skill entry.

- “Continue this interrupted task with the original requirements.”
- “Resume that chat, but return JSON. Keep the other requirements.”
- “Inspect these chats for interrupted work without sending messages.”
- “Resume the item I previously paused, within its original scope.”

Continue directly in the current chat. For another chat, verify its identity and context before messaging. Send `resume` when its requirements and next step are already clear. Supply only necessary changes otherwise. An inspection request does not authorize resuming work.

A user pause or stop is not an accidental execution failure. A new explicit resume request may authorize continuation without another redundant confirmation. Preserve the historical stop reason rather than relabeling it to pass a filter. Observe running work and address required input or approval instead of restarting it.

The `completed` status describes a turn. It does not prove the whole task is done: the turn may have asked a question or completed one stage. Check the actual output and artifacts.

For an explicit task, project, chat or time range, use that scope. Continue the current task directly when that is the request. With no target specified, a standalone resume request discovers all unarchived chats on every accessible Codex host, following pagination to its end; pinned and recent chats only affect priority. Verify and process each candidate as it is found rather than waiting for all pages or deep reads. Recheck idle status, authority and stop reason before each send. An inaccessible host or page is a reported coverage gap, not a reason to block independent accessible hosts or pages.

## 2. Distinct mechanisms

Messaging a desktop chat, continuing the current chat and resuming a CLI session are different operations. For CLI recovery, consult the installed CLI help and select the correct existing session. Reload applicable instructions and necessary files after compaction or an environment change, without discarding confirmed task facts. Success through one mechanism does not validate all the others.

## 3. Optional snapshot filter

`scripts/classify.py` reads a JSON array. Each record has a `thread` with its ID and chronologically ordered `turns`, plus a caller-verified `stop_intent`: `execution_interruption`, `user_pause`, `user_stop` or `unknown`.

```text
python scripts/classify.py snapshots.json
```

The helper neither retrieves conversations nor infers intent or sends messages. Its categories are preliminary. In particular, `closed_or_waiting` is not a task-completion verdict. Newly granted authority must be assessed separately; do not falsify the original stop reason to get `resume_candidate`.

## 4. Verification and limits

Distinguish submission, acceptance, running, turn completion and actual task completion. Read back an uncertain delivery before retrying. For side effects, inspect what already happened rather than assuming replay is harmless. No exactly-once transaction mechanism is provided.

Limited synthetic experiments support concise messages when context is sufficient. Small input differences in a target recovery turn do not establish whole-workflow token or monetary savings, or a causal cache benefit. Complex writes, approval recovery and compaction recovery remain outside those results.

Install the complete package, including SKILL, agents, references and scripts, from a fixed version of the selected source. Verify the actual read path and recovery results separately; readable source files do not establish installation or automatic discovery.

For host-managed goals, distinguish user pauses, account credits, goal token budgets and ordinary idle chats. Mark unavailable fields unknown. Goal recovery requires an authorized native action and readback of that goal; a new turn after a resume message does not establish a native Resume action or a budget reset.

### Codex goal-control adapter

Use only when the connected host is confirmed to own the target and exposes the required protocol; check its actual version/schema and target identity. An isolated synthetic test on App Server `0.174.0-alpha.17` observed that `thread/resume` left a goal paused. `thread/goal/set` with only the same `threadId` and `status: "active"` changed that goal; notification, independent `thread/goal/get`, and a restarted server all read active. Change only the authorized status, preserving the objective, budget and accounting; do not clear or increase tokenBudget as part of recovery.

That fixture had no budget limit, zero usage and no message or business turn. Cross-host control, desktop buttons, production budgets and credit-exhaustion recovery were not established. Check explicit user pauses and current continuation authority first. Running, approval-dependent or input-dependent work keeps its existing handling. If the connector lacks goal control or host identity is unknown, report that boundary; a separate isolated server is not a substitute for control of a production target.
