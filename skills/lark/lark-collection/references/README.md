# lark-collection

[中文](README_zh.md) · [Skill](../SKILL.md)

Collect explicitly configured Lark sources into one local Markdown inbox, retaining new and changed information, unhandled items and per-source checkpoints. Keep notices and reference material as information; pass reviewed obligations to the existing todo-collection workflow.

## Requirements and installation

Use Python 3.9+ and its standard library. Live collection uses an existing lark-cli and the relevant Lark domain skills. Comments reuse the complete lark-comment-review package; authentication follows lark-auth-reuse and the existing platform login. Both are registered internal dependencies. Prepare them alongside this package when copying manually.

Install the complete `skills/lark/lark-collection` directory from the supplied review checkout or a verified fixed release under `lark-collection`. Give its actual directory to knowledge-install or skill-installer, preview changes and preserve customization. An unpublished candidate is usable from its supplied checkout; do not assume it already exists on main. Copying SKILL.md alone is incomplete.

## Configure and collect

Copy the [blank example](profile.example.json) into the existing personal configuration directory. Fill the current user's open ID, exact objects and authorized scope before enabling sources, then link it from USER or its configuration index. Example sources start disabled. Keep real values, credentials, content and state in their appropriate private locations.

Run from the package root, replacing example paths:

```text
python -B scripts/collect_inbox.py --profile /path/to/profile.json --snapshot /path/to/inbox.json --report /path/to/inbox.md --work-dir /path/to/intake-work
```

The script verifies user identity and reads only enabled sources. Native read-only adapters cover `comments`, `im` and `document`. Use existing domain skills for Base, calendar, meetings, mail or approvals and provide their batches with `--batches /path/to/batches.json`. The [source reader guide](source-readers.md) describes supported paths and fields. A unified input format is separate from native automation and live verification of each type.

See the [batch and reviewed Todo handoff contract](batches.md) for the import shape and responsibility boundary. Already collected batches can also be ingested offline:

```text
python -B scripts/inbox.py ingest --profile /path/to/profile.json --batch /path/to/batches.json --snapshot /path/to/inbox.json --report /path/to/inbox.md
```

## Read and hand over

Open inbox.md for changes, unhandled information and gaps. Reuse inbox.json and the same output paths. Replaying unchanged input should add nothing; edits and new replies remain detectable. Failed or incomplete reads preserve accepted information and checkpoints.

Mark locally using the entire stable `id` from the snapshot as one argument:

```text
python -B scripts/inbox.py mark --snapshot /path/to/inbox.json --report /path/to/inbox.md --ids '<item-id>' --status read
```

Use `unread` or `archived` for other local states. Remote read receipts, resolved comments and completed work remain separate.

Read original context and replies before extracting an obligation. Follow todo-collection's reviewed-input contract, preserve original references and stable record identities, and reconcile against existing obligations. Ordinary information stays in the inbox. Conversation delivery or business dispatch uses its own authorization and receiving-side verification.

## Validation and operation

Run `python -B -m unittest discover -s tests -v` from this package root. Tests exercise intake, adapters, replay/changes, scope isolation and persistence failures. Report live access, semantic extraction, host invocation, scheduling and business writes only when verified.

Intake reads Lark and saves local results. For recurring operation, use automation-install with a confirmed time and target, then verify deployment. This package does not create schedules or expand resource access.

## Continuing an existing installation

Knowledge update maps the retired ID `lark-inbox` to `lark-collection`; only one formal package is distributed. Preview migration and preserve customization, reusing existing profile/snapshot/report paths rather than creating empty state. Persistent schemas `lark-inbox-profile/v1` and `lark-inbox-state/v1` and script filenames remain compatible. Renaming does not change local read/archive status, source scope or opaque cursors, or authorize business/schedule changes.

For first use, see [configuration and continuation](onboarding.md). Inspect existing settings first, recommend a bounded scope, and ask only blocking questions; reuse working profiles.

Optional [routing workflow](routing.md) and [disabled example](routing.example.json) provide local plans and receipt bookkeeping only. A confirmed native host sender/readback and explicit source-to-target authorization are still required; unknown outcomes never auto-retry.

An optional route `created_at_or_after` is an inclusive ISO timestamp with timezone. Compare original creation time only: later edits of older comments do not qualify. A present empty/invalid bound blocks that route; a matching record with missing/invalid creation time remains a gap. Omitting the field preserves historical unread routing. The disabled example leaves it blank until the user confirms a boundary; only explicitly configured selectors match.

`text_markers: ["@AI", "@agent"]` supports case-insensitive literal markers and full-width ＠ without a bot. Email fragments and longer words such as @aider/@agentic do not match. Existing mention_id remains compatible (OR when both are configured). A match is an intake candidate, never execution permission; all creation-window, authorization and unknown-receipt protections remain.

Optional profile `attention_markers: ["@AI", "@agent"]` labels literal matches beside original report items even without routing or a target. Matching shares the routing helper: case-insensitive, full-width ＠ supported, email and longer-word false positives excluded. The result snapshot keeps the report setting for mark redraws, while identity, scope, cursors and read status remain unchanged. Labels do not queue messages or authorize execution. Omit the field to retain the old report behavior.
