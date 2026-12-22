# scheduled-conversation-maintenance

[中文](README_zh.md)

Run the [conversation-maintenance skill](../../skills/conversation-maintenance/SKILL.md) for the selected conversation environment. Keep the project, schedule, target scope and output/state locations in [local configuration](config.example.yaml). The example creates no task and enables no cleanup.

Read [the prompt](prompt.md) and perform a manual check first. Default mode reports retained objects, exact candidates, unknowns and recovery evidence. Execute only the authorized object/action set applicable to that run, in the correct native caller context. A previous trial does not authorize future cleanups. Preserve current directories, local changes and ongoing work; compare exact object sets and keep action results separate from report-writing failures.

After the user confirms the concrete deployment, use automation-install and the host's native scheduling tools, then read back the task and validate the same prompt. Configuration, manual execution and natural triggers are separate outcomes. The shared definition has no fixed daily time, user identity or private workspace dependency.

Each scope.targets entry uses source, hostId and threadId. A readable thread identity only proves metadata coverage. If attachments can only be listed by the thread's own caller, record inaccessible attachment coverage separately.

An empty/unavailable scope is not permission to scan the host or account. Check mode must not wake business conversations for inventory; messaging another caller context requires explicit user coordination permission. The separately installed skill links to the formal Knowledge definition, not the runtime automation directory.

Optional sidebar maintenance is disabled in the example. Configure `execution.sidebar_maintenance` with check/execute mode, exact targets within `scope.targets`, authority and current purpose-rule references. Cross-workspace inspection uses conversation-maintenance; native positioning follows conversation-management. Confirmed purpose or explicit pause/resume decisions may authorize moves, while idle state cannot. Preserve manual changes, reconcile pending actions and verify exact readback. No move changes business runtime, project/cwd/Git/permissions or system archive state. Missing coverage produces candidates; this definition does not deploy or enable a scheduler.
