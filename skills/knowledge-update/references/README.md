# knowledge-update

Check or update adopted Knowledge skills and tools while preserving local customizations. An explicit full-catalog adoption follows the pinned official catalog and installs new packages at the recorded destination during updates. A selected adoption follows its selection. If the scope is missing, only confirmed adopted items are maintained.

```text
Use $knowledge-update to inspect this project's adopted skills and tools. Show differences without changing installations.
Use $knowledge-update to update adopted capabilities from their recorded sources, preserve customizations and verify the results.
```

Reuse the current mode, workspace, adoption records, pinned sources, exclusions and local changes. Ordinary text and existing records are sufficient; no mandatory configuration schema is required. Check mode leaves targets unchanged. Update mode follows the actual authorization.

Install the entire knowledge-update directory. It works independently and is also called by workspace-maintenance by default. Reuse one round's scope and results; do not update the same real target twice. An unchanged adopted source needs no repeated copy or record rewrite.

Report source and installed versions, preserved changes, exclusions, conflicts/failures, verification and reload requirements. File updates, runner discovery and actual invocation are separate observations.

For the same pinned commit, Git sources and saved source baselines accept CRLF/LF differences only in UTF-8 text without NUL bytes, while preserving the saved bytes. Download receipts remain byte-exact. Baseline conflicts are checked before writing that package. A partial result retains completed items; failures saving state after an installation report `installation_status` and `installation_written` so the next run can inspect and resume safely. See the [adoption procedure](adoption.md).

For a directory already selected and pinned, the optional [helper](../scripts/update_package.py) accepts `--current`, `--base`, `--incoming` and an external `--work-dir`. It previews by default; add `--apply` to update. It preserves extra local files and cleanly mergeable text changes, and reports overlaps without changing that package. Source selection, semantic decisions and runtime verification remain the Agent's responsibility.

Personal skills may use a confirmed username branch while common skills retain their own release sources. Pin each adopted item's commit: inherited common files on a personal branch are not a reason to downgrade them. Do not merge personal skills into common branches by default. A personal branch retains the repository's visibility, and a review-only draft is not an installed or released skill.

Windows file operations support extended long paths while results display ordinary paths. If Git cannot start in an excessively deep work directory, the helper leaves text merges in conflict without changing the target. Use a shorter external `--work-dir`; the target package can stay in place. Actual UNC share access still depends on the environment and permissions.

Preview official renames and any missing packages before writing. See the [adoption and rename procedure](adoption.md) for layer routing, backups and the package entry point.

[Skill](../SKILL.md) · [Comparison helper](updating.md) · [中文](README_zh.md)
