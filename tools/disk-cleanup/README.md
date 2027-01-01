# Disk Cleanup

**English** | [中文](README_zh.md)

Find the product-owned disk inventory tools and evaluate the scoped MCP candidate when authorized. Knowledge supplies discovery links; the complete Skill and program stay in the product repository. This directory is documentation, not an installable Skill or runtime package.

## Candidate and source

Product [PR #16](https://github.com/DreamSoul-AI/disk-cleanup/pull/16) tracks the candidate pinned to `af715f0af4b3078a27bd84ad5edcd350e23b5e3a`:

- [Complete product Skill](https://github.com/DreamSoul-AI/disk-cleanup/blob/af715f0af4b3078a27bd84ad5edcd350e23b5e3a/skills/disk-cleanup/SKILL.md)
- [MCP source setup and calling contract](<https://github.com/DreamSoul-AI/disk-cleanup/blob/af715f0af4b3078a27bd84ad5edcd350e23b5e3a/docs/MCP%20使用说明.md>) (Chinese)
- [Product release page](https://github.com/DreamSoul-AI/disk-cleanup/releases), for future official assets and checksums

The candidate is Ready for review, awaiting affected Owner approval of the public API/contract and integration into the product branches. Its CI and isolated protocol/wheel checks are available in the PR; an author cannot approve their own PR. There is no official MCP release package. Keep the [existing CLI source route](<../../docs/Installation and usage.md#disk-cleanup>) separate from candidate evaluation.

## Evaluate within the product contract

1. Read the fixed MCP guide. Source setup needs Python 3.10+; native scoped scanning is Windows-only. Explicitly select authorized scope IDs and an independent report directory: existing ordinary absolute directories, mutually non-overlapping, without volume roots or reparse/link ancestors. Host registration follows the user's actual authorization.
2. Call `get_capabilities` to inspect configured scopes, platform and limits. The MCP exposes exactly `get_capabilities`, `scan_scope` and `read_report`.
3. Generate and save a 32-character lowercase hexadecimal `operation_id` before `scan_scope`. Scanning reads the selected scope and persists receipts in the configured state directory; its `readOnlyHint` is false. The tool surface has no delete, migration or command-passthrough operation.
4. Inspect operation status and report coverage. Recover a lost response with `read_report` using the same ID; repeating `scan_scope` with matching original parameters returns historical state without rescanning. Preserve partial, unknown, missing or unverified results. A new scan needs a deliberate decision and a new ID. Reported logical bytes are not freed space; `release.status` remains `not_run`.

The full commands, schemas and recovery details remain in the fixed product guide. Source evaluation, official release installation and host registration each retain their own evidence. When the product is approved and released, verify its final revision, actual release assets and checksums; then validate discovery and calls from the authorized host. Knowledge's `all` catalog neither installs this candidate nor modifies a host configuration.
