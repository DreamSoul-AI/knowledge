# workspace-install

Workspace first setup defaults to the minimal entry set workspace-maintenance, workspace-sync and knowledge-update: project checks, materials/template synchronization and skill/tool updates. Explicit selected/all choices and existing adoption records retain their meanings; this is not an all-skills default.

A thin entry for the first Workspace preparation. It calls the existing knowledge-install template/first-adoption flow, defaulting to general or engineering templates and the two necessary update skills. Existing-workspace synchronization uses workspace-sync; Knowledge-only or full combined first setup can call knowledge-install directly.

No local Workspace checkout or installed knowledge-install is required to start. Use the host's existing installer to fetch only the missing complete dependency from a pinned public source:

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --ref <fixed-formal-commit> --path skills/knowledge-install --dest <actual-skills-directory>
```

Locate it at the actual installed path and read its [entry and bootstrap guide](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/knowledge-install). A missing sibling path is not a reason to require a private checkout or invent templates. If the installer itself is absent, follow the dependency's public bootstrap instructions. Keep file readability, host discovery and execution as separate observations.

Run its existing script, rather than a new wrapper command:

```text
python <actual-knowledge-install>/scripts/install.py --skills-dir <actual-skills-directory> --workspace <new-workspace> --work-dir <external-work-directory> --target-type general
python <actual-knowledge-install>/scripts/install.py --skills-dir <actual-skills-directory> --workspace <new-workspace> --work-dir <same-work-directory> --target-type general --apply
```

Use engineering for a software/research repository. Preserve targets, preview/update mode, source version and authorization. Read the original per-layer result and adoption record, retaining existing USER, project files and packages. Do not expand a Workspace-only request to all skills by default.

Without private read access, the original flow may install public prerequisites while reporting Workspace unavailable and overall partial/exit 2. A 404 may conceal a private resource; check identity and target without exposing credentials or private standards. Restore access and resume with the same work directory. A Knowledge-only selection remains a public-install result, not a completed Workspace.

The prior two-template, full-install and private-access evidence remains applicable within its recorded scope. This entry adds routing only and bundles no template payload, installer or update algorithm. It does not initialize accounts, runtimes, resource links or scheduling. Subsequent synchronization stays with workspace-sync.

[Skill](../SKILL.md) · [中文](README_zh.md) · [Management](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/workspace-management)
