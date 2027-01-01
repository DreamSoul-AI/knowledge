# workspace-sync

Install the complete folder. Read [SKILL.md](../SKILL.md) and [configuration](configuration.md) for scope and legacy compatibility. The [example](config.example.yaml) is Agent-readable configuration, not an executable CLI or scheduler.

workspace-sync handles workspace data and directory synchronization. workspace-maintenance coordinates workspace relationships, template adoption, installed-capability updates and maintenance verification. document-sync owns document content and successful baselines. Existing queues, receipts and scheduling remain in place. Optional personal-storage providers require an actually available adapter; a local sync folder is not proof of cloud upload.

## Standalone adoption

Pin the reviewed source commit and install the complete leaf package, including metadata, references, scripts where present, and declarations. For an explicitly reviewed unreleased revision, use its exact checkout; for a published revision, use the verified release commit. Do not infer that main already includes a particular revision.

Data synchronization can use this package alone with the platform/document dependencies required by the chosen route. Legacy template/adoption requests now need the complete workspace-maintenance package and knowledge-update from the same reviewed source. Keep the old template-adoption reference as a compatibility handoff; do not silently fall back to the former mixed update behavior. Existing runtime schedules are not changed by installing either package.

For a compatible batch of local Docx observations, receipts and resources, see [optional offline verification](local-verification.md). Use Python 3.11+ and a complete local checkout for optional Git checks. Review the summary first. This check never advances a sync baseline or confirms a remote transfer.
