# Document sync

One skill handles upload, download or bidirectional synchronization of one local Markdown and one remote document. Feishu is implemented and uses existing lark-cli, lark-doc and lark-drive. Keep the complete skill folder. The optional deterministic planner uses only Python's standard library and performs no transfer.

## Version and local installation
Version 0.2.2 supports small-scale use with a single Feishu document or an explicit list. The executing agent reads the skill and external rules, then uses existing tools for transfers; the included script only chooses an action and is not a standalone synchronization service. Validation covers text, tables, references, one PNG, one native Mermaid component and resource-only changes. Multiple resources, component replacement with comments and concurrent editing remain unverified.

Install the complete document-sync directory into your personal Codex skills directory, retaining SKILL.md, agents, references, assets and scripts. Exclude caches, execution records and personal configuration. The skill is discoverable on the next turn; read its installed SKILL.md explicitly during the installation turn. Replace every configuration placeholder before use.

To continue an existing Meeting Minutes result, the caller can provide the existing minutes, source identity, delivery configuration, paired cloud URL and earlier archive receipt. Check for existing results first, then hand the file to document-sync with direction upload. Reuse unchanged results and verified baselines instead of regenerating minutes or creating a copy to test delivery.

## Read-only checks and receipts

For an explicitly selected deletion policy, set `delete: remote_to_local`. Verify the remote deletion receipt, paired object identity, current local fingerprint and recovery evidence before removing the paired current file. Treat access failures, network errors and moves separately. Enable `isolate_conflicts: true` in a batch to report conflicting mappings and their dependants while continuing independent items. The planner returns `delete_local` or a diagnostic action. The executing agent performs and verifies filesystem operations. See the [deletion and batch workflow](workflow.md).

For a difference-only request, supply explicitly paired files and successful user-read snapshots as described in [read-only checks](check.md), then run `python scripts/check_snapshots.py checks.json`. Follow configuration, mappings and maintenance links to the latest successful receipt for the same object; verify its revision and independently read-back local and remote snapshots before declaring the baseline missing. The helper compares only supplied snapshots: it does not discover receipts, connect to Feishu or write baselines. Unchanged Markdown alone does not establish unchanged resources or native structure.

When both sides changed, first check for a newer successful receipt, then distinguish shared additions, unique changes and substantive disagreements. Keep duplicate content once in a candidate and preserve valid unique additions. Read-only requests never write back. Within existing sync authorization, actively merge verified compatible changes and use the original partial-update and read-back workflow. Preserve unresolved conflicts and the old baseline; a partial write does not make the whole document successfully synchronized.

## Resolve project rules
Do not copy company policies into the skill. Supply rule paths or full URLs in rules, or let the agent locate unspecified entries through the applicable AGENTS.md and its relevant indexes. Read the actual text and record sources plus content fingerprints or revisions. Configuration paths are relative to the configuration; links in AGENTS.md and indexes are relative to their containing files. An explicitly invalid rule path does not fall back silently. Missing required rules, access or unresolved conflicts stop the affected operation.

Installing the skill does not install lark-cli, platform tools or account permissions, and does not import company instructions from outside the caller's project. Other projects can use their own rules. The state helper does not discover natural-language policies.

## Reuse Feishu authorization
On the first Feishu connection or an authentication failure, locate and invoke the existing `lark-auth-reuse` skill before reading remote rules or documents. Reuse a valid check from this run when the execution identity, CLI, application and profile are unchanged; do not repeat authentication checks for every document operation. Local-only state planning does not connect to Feishu.

For `missing`, diagnose the execution identity and configuration or credential visibility before requesting another scan. A valid identity rejected by one document requires distinguishing user scopes, application scopes and resource permissions. Any necessary login or consent follows `lark-shared` through the existing authorization skill; do not introduce another login flow or copy credentials. See the [Feishu adapter](feishu.md).

## Explicit file lists
Version 0.2.2 also accepts explicitly listed documents and reuses the single-document workflow without recursive directory discovery. Give each item an id, local_path, remote_key, direction and distinct receipt. For a paired document, remote_key contains the platform and stable document ID; for a first upload, use the verified folder ID plus destination title. Paths in the list are relative to its file.

The helper accepts a JSON object with items. Each item additionally needs observed local and remote fingerprints and an optional verified baseline. An ambiguous list is rejected before any work; valid independent items can continue after an item-level conflict or failure. Resolve referenced identities before writing dependent bodies, and verify pending operations before retrying transfers. The helper only returns decisions, not a transfer or recovery service.

## Use
```text
Use $document-sync for ./meeting-output/minutes/review.md.
Configuration: ./delivery/feishu.yaml
Use upload for this delivery. Preserve both sides if both have changed.
```

For download, identify the remote document and local destination. For bidirectional work, explicitly choose both. See the [configuration](../assets/feishu.example.yaml). Configuration paths are relative to its file; the source is located in the caller's stated context. An explicit request may override direction and must be recorded. Never infer a missing direction.

Compare each side against its own successful baseline, not Markdown bytes against XML bytes. No changes means reuse; one-sided changes follow the permitted direction; two-sided changes preserve both versions and the old baseline while receipt and content review distinguish safe candidates from substantive conflicts. Missing tracked sides are not deleted or recreated automatically. Existing pairs without a baseline require confirmation.

Directory mappings match exact parent directories. Feishu exports may contain DocxXML references and extensions: preserve escapes, metadata and resources. Fingerprints must cover dependencies and native source data as well as the entry document. Keep the untouched export and materialize verified PNG images and native Mermaid components as relative local assets and fenced source. Unsupported resource preservation needs confirmation before writing.

Meeting Minutes can deliver validated local results through this same entry point using upload, without enabling download by default. Upload and download share mapping, identity, baseline and conflict handling rather than separate skill entry points.

Run `python scripts/sync_state.py snapshot.json` for a read-only decision and `python scripts/test_sync_state.py` for unit checks. Actual service and formatting behavior still require live validation. Substantive conflicts stop and deletions are not propagated. Within the authorized direction, the executing Agent merges compatible changes and reads them back; the fingerprint helper does not judge or merge content. Recursive synchronization, other platforms and scheduling are not implemented. Active-merge acceptance uses isolated file-backed snapshots, not a new live Feishu transfer.
