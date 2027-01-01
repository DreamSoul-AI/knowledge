# workspace-maintenance

Install the complete folder. Read [SKILL.md](../SKILL.md) and [configuration](configuration.md) for scope and legacy compatibility. The [example](config.example.yaml) is Agent-readable configuration, not an executable CLI or scheduler.

The bundled [read-only AGENTS checker](codex-agents-budget.md) inventories every included rule level in documentation workspaces and development repositories. Call its CLI or Python API from an existing maintenance program; it measures each effective chain separately. A separate budget plan/apply/restore helper can adjust only the budget key under a confirmed maintenance policy, preserving explicit zero, sufficient existing budgets and unrelated configuration. See the reference for explicit roots, exclusions, unknown results and exit codes.

Selected environment maintenance can also include [Codex project TOML](codex-project-config.md). Reuse the user's chosen profile and verify templates, Knowledge packages and client configuration separately. Its standard-library checker requires Python 3.11+ and does not select permissions, rewrite configuration or create schedules.

workspace-sync handles workspace data and directory synchronization. workspace-maintenance coordinates workspace relationships, template adoption, installed-capability updates and maintenance verification. document-sync owns document content and successful baselines. Existing queues, receipts and scheduling remain in place. Optional personal-storage providers require an actually available adapter; a local sync folder is not proof of cloud upload.

## Standalone adoption

Pin the reviewed source commit and install the complete leaf package, including metadata, references, scripts where present, and declarations. For an explicitly reviewed unreleased revision, use its exact checkout; for a published revision, use the verified release commit. Do not infer that main already includes a particular revision.

For maintenance that invokes synchronization or capability updates, provide the complete workspace-sync and knowledge-update packages from the same reviewed source. Check the actual installed paths and per-run authority; a missing dependency blocks only its selected route. The caller may use data-only workspace-sync independently. No scheduler is installed or switched.
