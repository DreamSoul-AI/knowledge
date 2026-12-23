# workspace-management

One routing entry for Workspace and Knowledge setup/update. It delegates execution rather than merging algorithms or renaming existing skills.

| Request | Execution skill |
| --- | --- |
| First Workspace preparation, with no local checkout required | [workspace-install](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/workspace-install) |
| Synchronize data and directories of an existing Workspace | [workspace-sync](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/workspace-sync) |
| Maintain workspace relationships, adopt templates/rules or coordinate adopted capabilities | workspace-maintenance (complete reviewed leaf package; verify release availability before installation) |
| First Knowledge installation, or complete Workspace plus Knowledge setup | [knowledge-install](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/knowledge-install) |
| Check/update already adopted skills or tools only | [knowledge-update](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/knowledge-update) |

Locate the actual readable installation and adoption record for the selected dependency. If a dependency is missing and installation is within the current authorization, use the host's existing skill-installer to install the complete package from a pinned release. For check-only requests, read the pinned package if accessible, complete the checks that can run read-only, and report any remaining gaps. An independently installed router does not imply its dependencies are present. Do not stop at a missing sibling path when the public package is available.

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --ref <fixed-formal-commit> --path skills/workspace-install skills/knowledge-install --dest <actual-skills-directory>
```

Pass only missing paths; preserve existing packages. The actual destination follows the host, project and user configuration. If the host installer itself is absent, use the [knowledge-install bootstrap guide](https://github.com/DreamSoul-AI/knowledge/blob/main/skills/knowledge-install/references/README.md#bootstrap-before-this-skill-is-installed). Public dependencies require no local private Workspace checkout. Private templates remain dependent on repository access.

Examples: a new engineering Workspace routes through workspace-install with the necessary initial dependencies; a whole-machine first setup routes directly to knowledge-install with the chosen full catalog; an existing Workspace check routes to workspace-sync without changing the mode or silently installing dependencies; an installed-skills-only update routes to knowledge-update. Explain a genuinely missing prerequisite and handle it within the permitted setup scope rather than turning a read-only request into installation.

Original knowledge-install, workspace-sync, knowledge-update and repository-setup calls remain usable. Repository creation remains repository-setup's responsibility. Explicit requests for a specific skill can use it directly. There are no host commands named `workspace-management install` or `workspace-management sync`.

Preserve the original targets, permissions, exclusions and user content. Read back the delegated result instead of merely claiming that another skill handled it. Missing private Workspace access leaves that layer incomplete while a first-install request may still complete the public Knowledge layer. Account, runtime and schedule initialization stay under their existing rules.

[Skill](../SKILL.md) · [中文](README_zh.md)
