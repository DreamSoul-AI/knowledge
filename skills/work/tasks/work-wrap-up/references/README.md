# work-wrap-up

Coordinate an explicitly scoped end-of-work round using existing summary, log, document-sync, message and conversation-wrap-up skills. Preserve unfinished work and verify which temporary activities actually stopped. A single conversation recommendation belongs to conversation-wrap-up; a standalone retrospective belongs to work-summary.

## Installation

Copy the complete `skills/work-wrap-up/` package to an Agent Skills directory, including references, scripts and agents. Read [SKILL.md](../SKILL.md) and check the dependencies actually needed for the selected scope. The package does not install clients, authenticate, create schedules or keep a daemon running. A local candidate is not evidence of published or installed adoption; pin the intended source version.

## Usage

Ask the agent to wrap up the already confirmed project/time range, reuse verified summaries and external results, apply only authorized deltas, assess which company materials belong in cloud collaboration and where, preserve concurrent edits, and report unfinished owners and actual stop receipts.

Use work-summary and conversation-review for evidence, personal-log only when log work is authorized, document-sync for paired document transfer, work-message for board context and deduplication, and conversation-wrap-up for repository and conversation closure. Select workspace-sync's path/configuration mode only when required; do not turn orchestration into a general environment upgrade. Missing dependencies remain explicit gaps.

For a complex batch, see [run records and the read-only planner](run-record.md). It reuses original business identities and receipts rather than introducing another task service. The Python helper only validates explicit JSON and proposes next actions; it never calls platforms or executes those actions.

## Validation limits

Offline planning and isolated behavior cases do not verify real Feishu writes, recipient access, messages, native Goals or stopped processes. Unexecuted external operations stay unexecuted. Do not create live messages or cloud documents merely to demonstrate the workflow.

When receiving component reports, reuse the work-summary check for material identity, scope, cutoff and gaps, and fill only real increments. Preserve a missing transcript as a gap for that item while consolidating unrelated verified results. Verbatim archiving and cloud distribution retain their own requirements and authorization.
