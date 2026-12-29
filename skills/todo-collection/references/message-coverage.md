# Message source coverage

Use `prepare_sources.py` after an authorized source-specific reader and Agent have reviewed message snapshots. It does not log in, fetch messages, resolve notification targets, infer language, create tasks or write logs. The original `reconcile.py` input remains supported.

## Configuration and input

Input schema is `todo-message-snapshots/v1`. Supply `now`, `configured_sources`, `reads`, optional previous `state`, current `hub`, `selection` and `max_age_seconds`. Each configured source has `channel`, `account_id`, `object_id`, timezone-bearing `since`/`until`, nonempty `scope_basis` and a boolean `authorized`. Source identity is the compact JSON array `[channel,account_id,object_id,since,until]`; use the `source_id(config)` helper rather than manually joining strings. A changed account/object/window starts at zero, and the old omitted scope leaves the output. Use a fixed authorized window while incrementally consuming its pages. No credentials belong in input or checkpoints.

`reads` maps those stable identities to `{pages:[...]}` or `{error:"..."}`. Unconfigured reads are ignored and counted. Every configured but absent read remains a `not_read` gap. Pages use the original `from`/`to`, `observed_at`, `complete` and `has_more` contract, with `records` instead of reviewed `items`. Channel components must be actually covered:

| Channel | Required components | Meaning |
| --- | --- | --- |
| `im` | `messages`, `replies` | Explicitly scoped IM conversation and replies |
| `work_message` | `body`, `comments`, `replies` | Board body and complete comments/replies, not IM |
| `document_comment` | `comments`, `replies` | Document discussion, not proof that document body was read |
| `notification` | `notifications` | Locator only, not original content |

The wrapper checks these components before mapping to legacy reconciler names. Public output preserves the channel. The mapping is an internal compatibility detail, never a claim that document body or IM was read.

Every record has nonempty `id`, `source_ref`, `created_at`, `modified_at` and, normally, nonempty `sender_id`, optional `reply_to`, and `status` (`available` default, `deleted`, `inaccessible`). Modification time must be in the configured window and no later than observation. Old messages edited in the current window remain readable. Sender and scope are supplied attribution, not verified host identity.

## Reviewed extraction

For an outstanding/completed/withdrawn obligation, attach `obligation` using the existing input-contract item fields, except `record_id` and `source_ref` come from the message wrapper. Require a reviewed `signal` (`explicit_assignment`, `self_commitment`, `reviewed_obligation`) and nonempty `responsibility_basis`. Preserve the author, explicit executor, assignment evidence, completed part and remaining deliverable during extraction. A signal label or free text basis is not a semantic verifier: the Agent still reads the original and follows the user's configured signals.

### Structured mentions and responsibility

Inspect native structured mentions before flattening message text. For example, a Feishu comment may carry `content.elements[].type="person"` and `person.user_id` separately from its text runs. Retain the native ID, surrounding action, author and reply relationship in the authorized source snapshot. Resolve that ID using the configured account/person mapping. A display name, an `@` string or the message author alone cannot establish the executor. Preserve the reviewed finding and its source locator in the existing `responsibility_basis` and `identity_basis` fields. The wrapper retains the finding, not raw rich-text elements, and performs no identity lookup or semantic assignment.

| Evidence in the complete thread | Reviewed handling |
| --- | --- |
| Another person writes their own TODO, or is only notified or quoted | Keep the author and mention identity distinct. Do not create the current user's implementation obligation from that evidence alone |
| A reply explicitly assigns an action to a native person ID | Attribute that action to the verified assignee. Keep a separate review or decision promised by the current user |
| Someone forwards the request or reports a handoff | Record the completed transfer stage. Confirm who still owes the final delivery before changing that obligation's owner or status |
| An obligation is clear but the person mapping or assignment remains uncertain | Use `disposition="review"` and state the missing evidence. If no obligation is established, retain metadata with the unresolved/exclusion basis and report the responsibility gap |

Read later replies for a valid change of assignment, cancellation or delivery. Apply a confirmed decision to the exact obligation under the [existing withdrawal contract](input-contract.md#后续决定与既有义务). Keep other deliverables from the same discussion. These are source-review decisions before the JSON helper runs, not automatic parsing based on keywords or the presence of a person element.

### Other reviewed records

Non-obligations use `obligation:null` and nonempty `exclusion_basis`, such as only sharing material, another person's self-assignment, or no confirmed responsibility. They remain metadata without a task candidate. Notifications additionally require `resolved_original_ref` and never accept an obligation; use a separately read original source to establish any candidate. Unresolved originals are gaps, including search-zero cases. Do not fabricate an empty successful page for an unresolved notification.

Explicit shared matter/obligation IDs merge original and manually reposted board evidence, preserving both source references. Similar titles alone do not establish shared IDs. For an edited record, keep the same record/obligation identity and increase its revision. If an edit changes the deliverable identity itself, explicitly withdraw the old obligation and record the new one; do not silently remap a record and leave the old candidate alive.

The reconciler enforces this using the configured source identity plus record ID against committed observations, including withdrawals tentatively applied in the current page. A first extraction may contain several independent deliverables from one message, and later updates to those already known identities remain valid. Introducing a different identity while the committed message still supports an unwithdrawn old obligation fails the entire page with `record_identity_remap_requires_withdrawal`; the cursor and message metadata stay at the last committed page. A replacement may follow an explicit withdrawal in a committed earlier page or earlier in the same successfully committed page. A withdrawal in a rejected page does not authorize a later remap.

An inaccessible record fails its page. A deleted record without a reviewed explicit withdrawal also fails; disappearance never implies completion. A deleted record can carry `withdrawn=true`, `completed=false`, nonempty `withdrawal_basis` and a new revision only after obligation cancellation is separately established. A reply confirming delivery can record completed status with the original/current obligation identity and distinct source reference. Existing reconciliation rules retain conflicts across sources for review rather than arbitrarily deciding which reply wins.

## Checkpoint and result

Output retains candidates, suppressed, coverage and next_state. Coverage additionally includes channel, scope and `committed_pages` (the number of successfully validated pages before any failure). Metadata is stored only for committed pages, in `next_state.message_metadata`, and exposed as `message_records`. It preserves IDs, author, links, timestamps, reply/notification relationships and extraction basis, without raw message bodies. Empty successful pages retain earlier metadata/candidates. Failed pages cannot update either cursor or metadata. Revoked or omitted scopes remove their metadata and cached support from the new output. Historical checkpoint files remain sensitive and are not deleted automatically.

Persist output before using its next_state. The scope key intentionally changes with account/object/window, so an old cursor cannot silently continue a different source. Integer cursors are adapter-local sequence positions, not opaque platform pagination tokens: the actual platform reader must durably map its opaque continuation and revision to this sequence, preserving gaps and unknown outcomes. This helper does not implement that live reader or prove its pagination.

## Run and limits

From the complete skill directory, with Python 3.9+ standard library:

```text
python -B -X utf8 scripts/prepare_sources.py references/message-example.json --output message-result.json
python -B -X utf8 -m unittest discover -s tests -v
```

The synthetic example intentionally omits two configured reads, so it produces gaps alongside a candidate. It is not a demonstration of full real-platform coverage. Tests cover per-channel coverage, metadata, explicit identity merge, edits, withdrawals/completion, sharing-only records, unresolved notifications, missing replies, failed pages, scope changes and revocation. Source access, actual semantic extraction and center/log writes remain outside these offline tests.

## Native system events with unknown authors

Existing v1 records keep the same requirements by default (`sender_status: "known"`). An IM-channel reviewed non-obligation native system event may explicitly supply `sender_status: "unknown"`, `sender_id: null`, `message_type: "system"`, `status: "available"`, `obligation: null`, and a nonempty `exclusion_basis`. The type must come from the original platform record, not from guessing an unknown author's role; the existing source reader and reviewer are responsible for that attribution. Source account/object, stable native message ID, original link and real created/modified timestamps remain mandatory and checked. This branch never generates an obligation. A non-system message, an obligation, a missing/placeholder author value, missing identity/time, or unavailable record cannot use this exception.

`sender_status` describes author attribution only; it is not the message availability `status`. Do not fabricate an author or use observation time as a missing message timestamp. Both fields are retained in committed message metadata without body text. Whole-page failure still preserves the last successful cursor and metadata. Raw reader success checkpoints and strict reviewed-page checkpoints remain distinct; a semantic gap does not require fetching unchanged raw pages again. Empty increments preserve committed metadata, including an unknown author; no scope identity or cursor semantics change.
