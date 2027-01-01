# knowledge-install

Prepare public Knowledge skills and authorized Workspace templates from one entry, without an existing local Workspace checkout. Missing private access leaves Workspace explicitly incomplete while public skills can still install. Continue later from the same work directory; subsequent updates belong to workspace-sync and knowledge-update.

## Bootstrap before this skill is installed

Ask Codex to use its existing skill-installer to install the complete directory at:

```text
https://github.com/DreamSoul-AI/knowledge/tree/main/skills/knowledge-install
```

Or run the existing host installer without private Workspace access:

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/knowledge-install --dest <actual-host-skills-directory>
```

Keep SKILL, metadata, references and scripts together. Use `$knowledge-install` on the next turn and verify actual host discovery/reload. If the built-in installer is unavailable, obtain the complete public skill and the existing [skill-installer](https://github.com/openai/skills/tree/main/skills/.system/skill-installer), retaining its dependencies and license; supply its script with `--installer`. This entry does not install Python or the host application.

## Preview and apply

Requires Python 3.10+, network access and the existing installer. Reuse GitHub CLI identity for private Workspace access; public Knowledge uses HTTPS independently. Choose the actual host destination, Workspace target and a preferably short external work directory that does not contain either target, or sit inside one.

```text
python <this-skill>/scripts/install.py --skills-dir <actual-host-skills-directory> --workspace <new-workspace> --work-dir <external-work-directory> --target-type general --all-skills
python <this-skill>/scripts/install.py --skills-dir <actual-host-skills-directory> --workspace <new-workspace> --work-dir <same-work-directory> --target-type general --all-skills --apply
```

Use `engineering` for a software/research repository. Workspace first setup defaults to workspace-maintenance, workspace-sync and knowledge-update, covering project checks, material/template synchronization and skill/tool updates. Knowledge-only setup keeps workspace-sync and knowledge-update; choose `--all-skills` explicitly or `--skills learn work-summary`. The full catalog is derived from primary SKILL.md directories in the pinned source, excluding legacy compatibility entries. It does not include external Figma packages, plugins or personal branches.

Preview may download sources and write plans/cache, but leaves both targets unchanged. Resolve formal main to fixed commits once and reuse `sources.lock.json` in that work directory. Explicit `--knowledge-ref` or `--workspace-ref` can select a trial source; label it accordingly. Use a new work directory for a changed source and let the update skills handle adopted capabilities. The pinned updater blob is checked before execution; refresh this installer if the official helper changes.

Pass `--installer <actual-install-skill-from-github.py>` when the existing installer is outside its normal Codex location. CODEX_HOME/user home locate the installer only; `--skills-dir` always selects the actual destination.

Choose `--knowledge-only` to skip Workspace explicitly; `--workspace` is then optional. When both layers are requested but Workspace is unavailable, public installation continues and the result is `partial` with exit code 2. Inspect `result.json` rather than assuming public installation also failed. A 404 can hide a private repository; check source, identity and read permission. Restore access and repeat using the same target and work directory: completed skills are not reinstalled. Arbitrary user-supplied template ZIPs are not an implemented source adapter.

## Preserve and report

General-workspace navigation is installed at `docs/资料入口.md` and `docs/目录映射.json`, with optional cloud mappings at `docs/云端资料映射.json`. Treat the old project `.workspace/repo` only as an explicit migration source: compare existing destinations, retain customization and recovery copies, then switch the entry. New installs and retries do not create the old directory.

When an adoption record has moved to the tool's native state location, add `--record <current-adoption-record.json>`. The installer checks its repository and declared layer against `--skills-dir`, and reuses its selection/exclusions by default. Keep the original record, state receipts and baselines authoritative; installation receipts in the work directory do not replace them. Subsequent knowledge-update runs use explicit `--record` and `--state-dir` paths and an independent `--work-dir`. Verify actual files and locks in the executing host; identical path strings do not establish visibility across hosts.

Existing skill packages are left intact, with differences referred to knowledge-update. Template comparison, conflicts, backup and readback reuse the formal updater; USER and unrelated project files remain local. A cache mismatch is rejected. `adoption.json` records adopted items and incomplete layers; successful template baselines survive a later installation failure. Save the adoption record in the workspace's existing private configuration and keep its path available to later updates. It records the chosen catalog scope and installation root. Keep private caches, backups and receipts local.

Report tools/runtime setup, platform accounts/resource access, shared-resource links and scheduling as separate follow-up work. This entry does not install global tool packages, copy credentials, register Heartbeat, enable private Git synchronization or distribute rules to other repositories. Copying skills is not proof of runtime readiness or host discovery.

The orchestration is adapted from Workspace [draft #124](https://github.com/DreamSoul-AI/workspace/pull/124); its template mapping and isolated evidence are reused, while Workspace retains template ownership. No private standards text is bundled here. The prior Windows CODEX_HOME probe established discovery and full-body loading for two update skills using a local protocol recorder, not actual model execution. New-machine, cross-platform, account and scheduler claims remain outside that evidence. See the PR's sanitized validation record for this entry's bounded tests.

[Skill](../SKILL.md) · [中文](README_zh.md)

Explicitly selecting a still-published old-name compatibility package includes its canonical dependencies. Default all-skills selection excludes duplicate compatibility entries; unknown or duplicate selections remain errors.
