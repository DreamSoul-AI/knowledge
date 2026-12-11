# DreamSoul Knowledge

**English** | [**中文**](README_zh.md)

Reusable Agent skills, standalone tools and automation definitions. Choose by purpose; each skill maintains its instructions and actual dependencies.

## Get started

- For environment setup or updates, start with [workspace-management](skills/workspace-management/SKILL.md). Direct entries below also cover Knowledge-only installation, Workspace preparation and updates to adopted capabilities.
- To use one skill, send the example below to Codex and replace `paper-analysis` with a skill directory name.

```text
$skill-installer
Install the complete skill package at https://github.com/DreamSoul-AI/knowledge/tree/main/skills/paper-analysis.
```

See [Installation and usage](<docs/Installation and usage.md>) for bootstrapping the management entry, manual installation, external Figma installation and old-name migration. Install complete packages and preserve personal changes; prepare tools, accounts and scheduling as documented.

## Skills

[Environment and installation](#environment-and-installation) · [Work and collaboration](#work-and-collaboration) · [Conversations](#conversations) · [Research](#research) · [Engineering and runtime](#engineering-and-runtime) · [Platform integrations](#platform-integrations) · [Design](#design)

### Environment and installation

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [workspace-management](skills/workspace-management/SKILL.md) | Choose the Workspace and Knowledge setup or update route | [Usage](skills/workspace-management/SKILL.md) |
| [workspace-install](skills/workspace-install/SKILL.md) | Prepare Workspace for the first time through the existing installer | [Usage](skills/workspace-install/SKILL.md) |
| [knowledge-install](skills/knowledge-install/SKILL.md) | Install public capabilities and prepare Workspace when access permits | [Usage](skills/knowledge-install/SKILL.md) |
| [knowledge-update](skills/knowledge-update/SKILL.md) | Update adopted skills and tools while preserving local changes | [Usage](skills/knowledge-update/SKILL.md) |
| [workspace-sync](skills/workspace-sync/SKILL.md) | Merge workspace rules and hand off adopted-capability updates and configured document sync | [Usage](skills/workspace-sync/SKILL.md) |
| [automation-install](skills/automation-install/SKILL.md) | Inspect existing schedules and deploy selected automation definitions | [Usage](skills/automation-install/SKILL.md) |

### Work and collaboration

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [wrap-up](skills/wrap-up/SKILL.md) | Inspect closeout readiness first; execute remaining steps when requested | [English](skills/wrap-up/references/README.md) / [中文](skills/wrap-up/references/README_zh.md) |
| [work-summary](skills/work-summary/SKILL.md) | Consolidate results, evidence and unfinished work | [English](skills/work-summary/references/README.md) / [中文](skills/work-summary/references/README_zh.md) |
| [learn](skills/learn/SKILL.md) | Turn work evidence and feedback into reusable practices, retaining cases and adoption status | [Usage](skills/learn/SKILL.md) |
| [lexicon](skills/lexicon/SKILL.md) | Resolve ambiguous names and maintain scoped dictionaries of canonical terms | [Maintenance](skills/lexicon/references/maintenance.md) |
| [work-message](skills/work-message/SKILL.md) | Prepare board-specific work messages and deliver as authorized | [English](skills/work-message/references/README.md) / [中文](skills/work-message/references/README_zh.md) |
| [meeting-minutes](skills/meeting-minutes/SKILL.md) | Summarize meetings using supplied material and rules | [English](skills/meeting-minutes/references/README.md) / [中文](skills/meeting-minutes/references/README_zh.md) |
| [project-progress-sync](skills/project-progress-sync/SKILL.md) | Reconcile logs and tasks, then synchronize authorized progress changes | [English](skills/project-progress-sync/references/README.md) / [中文](skills/project-progress-sync/references/README_zh.md) |
| [recruitment-posting](skills/recruitment-posting/SKILL.md) | Draft a candidate-facing job posting in the team's current format | [Usage](skills/recruitment-posting/SKILL.md) |
| [recruitment-plan](skills/recruitment-plan/SKILL.md) | Prepare channel copy, start conditions and the recruiting handoff | [Usage](skills/recruitment-plan/SKILL.md) |
| [recruitment-research](skills/recruitment-research/SKILL.md) | Research comparable jobs, compensation and channels with traceable evidence | [Usage](skills/recruitment-research/SKILL.md) |

### Conversations

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [conversation-management](skills/conversation-management/SKILL.md) | Manage selected chats and route related work | [Usage](skills/conversation-management/SKILL.md) |
| [conversation-review](skills/conversation-review/SKILL.md) | Review available records, decisions and corrections | [English](skills/conversation-review/references/README.md) / [中文](skills/conversation-review/references/README_zh.md) |
| [conversation-archive](skills/conversation-archive/SKILL.md) | Preserve original records using the supported adapter | [English](skills/conversation-archive/references/README.md) / [中文](skills/conversation-archive/references/README_zh.md) / [ZIP with review](skills/conversation-archive.zip) |
| [conversation-resume](skills/conversation-resume/SKILL.md) | Continue authorized work from its actual stopping point | [English](skills/conversation-resume/references/README.md) / [中文](skills/conversation-resume/references/README_zh.md) |
| [conversation-refresh](skills/conversation-refresh/SKILL.md) | Read affected workspace rules in the selected chats | [English](skills/conversation-refresh/references/README.md) / [中文](skills/conversation-refresh/references/README_zh.md) |

### Research

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [brainstorm](skills/brainstorm/SKILL.md) | Compare research or design directions, then turn the chosen direction into a proportionate design | [Usage](skills/brainstorm/SKILL.md) |
| [general-search](skills/general-search/SKILL.md) | Research technologies, tools and engineering practices | [English](skills/general-search/references/README.md) / [中文](skills/general-search/references/README_zh.md) |
| [literature-search](skills/literature-search/SKILL.md) | Search academic literature, synthesize reviews and reusable research assets | [English](skills/literature-search/references/README.md) / [中文](skills/literature-search/references/README_zh.md) |
| [paper-intake](skills/paper-intake/SKILL.md) | Verify and file selected papers, reconcile indexes and hand off configured sync targets | [English](skills/paper-intake/references/README.md) / [中文](skills/paper-intake/references/README_zh.md) |
| [paper-analysis](skills/paper-analysis/SKILL.md) | Critical reading of selected papers | [English](skills/paper-analysis/references/README.md) / [中文](skills/paper-analysis/references/README_zh.md) |
| [research-plan](skills/research-plan/SKILL.md) | Research ideas, study plans, and experiment protocols | [English](skills/research-plan/references/README.md) / [中文](skills/research-plan/references/README_zh.md) |

### Engineering and runtime

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [code-analysis](skills/code-analysis/SKILL.md) | Deliver separate architecture and source-structure reports from the same code version | [Usage and migration](skills/code-analysis/references/README.md) |
| [filescan](skills/filescan/SKILL.md) | Build or reuse source evidence tables for code analysis and changes to existing systems | [Skill](skills/filescan/SKILL.md) / [separate CLI](https://github.com/DreamSoul-AI/filescan) |
| [code-design](skills/code-design/SKILL.md) | Design target responsibilities and file layout, with tradeoffs and acceptance checks | [Usage](skills/code-design/SKILL.md) |
| [code-to-figma-workflow](skills/code-to-figma-workflow/SKILL.md) | Reconstruct editable Figma from code and deliver a feature inventory, specs and acceptance records | [English](skills/code-to-figma-workflow/references/README.md) / [中文](skills/code-to-figma-workflow/references/README_zh.md) |
| [python-environment](skills/python-environment/SKILL.md) | Inspect, prepare and troubleshoot Python environments | [English](skills/python-environment/references/README.md) / [中文](skills/python-environment/references/README_zh.md) |
| [public-website-deployment](skills/public-website-deployment/SKILL.md) | Deploy and update static sites, manage domains and migrations | [English](skills/public-website-deployment/references/README.md) / [中文](skills/public-website-deployment/references/README_zh.md) |
| [agent-experiment](skills/agent-experiment/SKILL.md) | Run bounded Agent experiments and assess observed behavior | [English](skills/agent-experiment/references/README.md) / [中文](skills/agent-experiment/references/README_zh.md) |
| [multi-agent](skills/multi-agent/SKILL.md) | Coordinate Agents and adapt roles as needed; Codex trial | [Usage (Chinese)](skills/multi-agent/SKILL.md) |
| [repository-setup](skills/repository-setup/SKILL.md) | Set up a repository from its purpose through templates, local initialization and a verified first delivery | [Usage](skills/repository-setup/SKILL.md) |

### Platform integrations

| **Platform** | **Skill** | **Purpose** | **Usage** |
| --- | --- | --- | --- |
| Feishu | [calendar-meeting-archive](skills/calendar-meeting-archive/SKILL.md) | Reuse existing results and archive calendar meetings by ownership | [English](skills/calendar-meeting-archive/references/README.md) / [中文](skills/calendar-meeting-archive/references/README_zh.md) |
| Feishu | [document-sync](skills/document-sync/SKILL.md) | Sync selected documents with baseline and conflict checks; Feishu supported | [English](skills/document-sync/references/README.md) / [中文](skills/document-sync/references/README_zh.md) |
| Feishu | [lark-auth-reuse](skills/lark-auth-reuse/SKILL.md) | Reuse existing Feishu authorization across chats and diagnose execution-identity differences | [English](skills/lark-auth-reuse/references/README.md) / [中文](skills/lark-auth-reuse/references/README_zh.md) |
| Antigravity | [antigravity-setup](skills/antigravity-setup/SKILL.md) | Prepare App/CLI, Windows entry points, authentication and MCP verification | [Installation](skills/antigravity-setup/references/windows.md) / [Verification](skills/antigravity-setup/references/verification.md) |
| Antigravity | [antigravity-cli](skills/antigravity-cli/SKILL.md) | Dispatch and resume authorized CLI tasks; verify adopted desktop bridge handoffs | [Operations and diagnostics](skills/antigravity-cli/references/session-and-diagnostics.md) |
| Grok | [grok](skills/grok/SKILL.md) | Choose Grok Bot or the standalone Grok Build CLI; resume tasks and verify actual results | [Unified entry](skills/grok/SKILL.md) / [Bot skill](skills/grok-bot-cli/SKILL.md) / [Bot guide](skills/grok-bot-cli/references/connection.md) |
| GitHub | [github-summary](skills/github-summary/SKILL.md) | Receive versioned Learnings and consolidate them by recipient | [English](skills/github-summary/references/README.md) / [中文](skills/github-summary/references/README_zh.md) |
| Windows | [cpu-memory-cleanup](skills/cpu-memory-cleanup/SKILL.md) | Read Windows memory and perform requested working-set cleanup | [English](skills/cpu-memory-cleanup/references/README.md) / [中文](skills/cpu-memory-cleanup/references/README_zh.md) / [ZIP](skills/cpu-memory-cleanup.zip) |

### Design

| **Platform** | **Skill** | **Purpose** | **Installation** |
| --- | --- | --- | --- |
| Figma | [figma-design](https://github.com/DreamSoul-AI/figma/blob/main/src/figma-design/SKILL.md) | Create editable designs, define interaction strategies and verify actual prototype outcomes | [v1.1.2 release and installation](https://github.com/DreamSoul-AI/figma/releases/tag/figma-design-v1.1.2) · Figma repository access required |

## Tools

| **Platform** | **Tool** | **Purpose** | **Usage** |
| --- | --- | --- | --- |
| Grok Bot | [grok-bot-cli](tools/grok-bot-cli/) | Launch the locally installed upstream CLI | [English](tools/grok-bot-cli/README.md) / [中文](tools/grok-bot-cli/README_zh.md) |
| Codex / VS Code / Windows | [codex-vscode-windows-notify](tools/codex-vscode-windows-notify/) | Native Windows notifications for Codex turns in VS Code | [English](tools/codex-vscode-windows-notify/README.md) / [中文](tools/codex-vscode-windows-notify/README_zh.md) |
| Windows | [cpu-memory-cleanup](tools/cpu-memory-cleanup/) | Reusable memory package and CLI entry; no duplicated cleanup implementation | [English](tools/cpu-memory-cleanup/README.md) / [中文](tools/cpu-memory-cleanup/README_zh.md) |
| Local filesystem | [shared-repository-resources](tools/shared-repository-resources/) | Reuse configurable directory resources; new examples use `shared/` storage and `.shared/` entries | [English](tools/shared-repository-resources/README.md) / [中文](tools/shared-repository-resources/README_zh.md) |

## Automations

The [automation index](automations/README.md) maintains available definitions, configuration and validation scope in one place. Use [automation-install](skills/automation-install/SKILL.md) for first adoption. Codex defaults to local Heartbeat continuing a designated chat; select other modes explicitly. A repository definition does not mean a task is enabled in the user's environment.

## Maintenance and license

[Repository conventions](REPO.md) · [Documentation and historical evidence](docs/README.md) · [MIT license](LICENSE). Maintenance rules govern contributors; public skill installation does not require access to private company materials.
