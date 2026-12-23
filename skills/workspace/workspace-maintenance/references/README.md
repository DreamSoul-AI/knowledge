# workspace-maintenance

Install the complete folder. Read [SKILL.md](../SKILL.md) and [configuration](configuration.md) for scope and legacy compatibility. The [example](config.example.yaml) is Agent-readable configuration, not an executable CLI or scheduler.

workspace-sync handles workspace data and directory synchronization. workspace-maintenance coordinates workspace relationships, template adoption, installed-capability updates and maintenance verification. document-sync owns document content and successful baselines. Existing queues, receipts and scheduling remain in place. Optional personal-storage providers require an actually available adapter; a local sync folder is not proof of cloud upload.

## Standalone adoption

Pin the reviewed source commit and install the complete leaf package, including metadata, references, scripts where present, and declarations. For an explicitly reviewed unreleased revision, use its exact checkout; for a published revision, use the verified release commit. Do not infer that main already includes a particular revision.

For maintenance that invokes synchronization or capability updates, provide the complete workspace-sync and knowledge-update packages from the same reviewed source. Check the actual installed paths and per-run authority; a missing dependency blocks only its selected route. The caller may use data-only workspace-sync independently. No scheduler is installed or switched.
