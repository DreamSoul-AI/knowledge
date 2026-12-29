# conversation-wrap-up

Close out one round of work in a conversation: report results, remaining work, whether it can pause, and where to resume. The whole project need not be finished.

## Use

Install the complete `conversation-wrap-up` directory, then ask:

```text
Use $conversation-wrap-up to close out this round. Reuse the existing summary and report the results, remaining work, anything I need to handle, and the next starting point.
```

A request to “wrap up” means finishing the remaining actions already authorized for this round. If a native Goal is active on the thread, pause or complete it via `update_goal` and read it back before sending the final reply. If a merge is in scope and the repository requirements are met, merge it, verify the target branch, and clean up unused short-lived branches and isolated worktrees; in Codex desktop sessions, also inspect `list_attachments` and call `remove_attachment` to detach closed `pull_request` and retired `worktree` entries (`delete_thread` permanently deletes local child-thread transcripts, so invoke it bottom-up on verified child IDs only when UI cleanup is requested and raw audit transcripts are no longer needed). When asked only whether the work can close, check its status and advise. Follow explicit instructions to keep a draft, skip the merge, or stop immediately.

## Multiple conversations

Only combine conversations when requested, and retain each conversation's results, remaining work, pause decision and next entry. One finished conversation does not make every conversation complete. Report unavailable sources and unknown running states honestly.

Summaries, messages, logs, archives and releases are used when the current task needs them, not as mandatory closeout steps. This skill provides no background execution, reminders or additional publication authority.

When handing off existing summaries or conversation material, use the lightweight work-summary check to identify the actual source, scope, cutoff and gaps. Reuse valid material without another form, and keep run records distinct from verbatim archives.
