# workspace-sync

Install the complete `skills/workspace-sync/` folder into your runner's skill directory, including metadata and references. Compare an existing installation and preserve local customizations.

Ask: `Use $workspace-sync to update my workspace.` By default, update the identified local workspace's rules, templates and adopted capabilities, preserve project and personal settings, and read back the result. Inspection requests produce a preview without target writes.

Optionally ask to also update organization repositories, or select `github_distribution.enabled: true` in runtime configuration. Resolve organization, repositories, target branches and exclusions from existing configuration and adoption records without asking the user to repeat a known list. A list of repositories alone does not select remote distribution. Reading a GitHub source is distinct from writing to GitHub; this is a configuration field, not a CLI flag.

The optional remote path retains the existing commit, PR, checks, merge and readback workflow. Cloud destinations and download packages enter only when separately included in this round's delivery scope. Briefly surface the option when the maintainer's role and current goal make it relevant; continue the default local work without a mandatory approval question.

This skill owns Workspace templates and delegates adopted skills and tools to [knowledge-update](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/knowledge-update/SKILL.md) once per round, sharing scope, pinned sources and authorization. Provide the complete knowledge-update directory or its readable entry point when installing this skill; this does not install every Knowledge skill. Both skills keep targets unchanged in check mode. Update mode reuses adoption records and results for targets already handled in the same round. No weekly schedule is created by this workflow.

[Skill](../SKILL.md) · [中文](README_zh.md)

See [workspace path reconciliation](workspace-paths.md) for Feishu-to-local moves, local-to-Feishu moves, and changes on both sides. Write only in the selected direction and with effective permission. Use `document-sync` to compare document contents against the latest successful baseline for the same pair.

## Optional Drive downloads

When requested or selected by `drive_download`, follow [Drive intake](drive-download.md) to discover original objects under configured roots. Complete the initial recursive pagination, then reconcile changes, unpaired originals and retries. An inventory entry without a verified content pair remains pending. Deduplicate shortcuts by original type and token, use the latest successful document-sync baseline for existing pairs, and resolve actual local targets before downloading new originals. Check mode only prepares a queue; cloud deletion never deletes local material, and downloads do not expand a private-Git allowlist.

Exact cloud-name bindings can be supplied through `drive_download.name_map` / `--name-map`; see [registered names](drive-download.md#已登记的云名称映射). A binding applies to one original type/token and cloud name, retains existing pair paths, and does not relax unsafe-name or collision checks.

## Optional private Git

The default pulls and merges local templates/rules and calls knowledge-update once. Private Git is off unless explicitly selected with private_git.enabled, repo, branch, allowlist and required dependencies. See [private Git](private-git.md) and [configuration](config.example.yaml). Organization distribution remains independently selected by github_distribution.enabled. Check mode writes to neither remote path.

knowledge-update retains its name and does not call back.


Existing Docx pairs are reconciled every round as well as discovering new originals. The bundled `reconcile_existing_docx.py` reads verified success receipts and current whole-document observations without network or document writes; see [existing pairs](drive-download.md#五持续核对已有正文配对). Store returned observation state separately for stable repeat detection. Later failures retain the last successful baseline; local edits and unresolved native resources remain protected. Complete installation includes both scripts, metadata and references.
