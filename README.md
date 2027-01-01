# DreamSoul Knowledge

**English** | [**中文**](README_zh.md)

Open, reusable **Agent Skills**, standalone **Tools**, and **Automation** definitions. Built around the standard `SKILL.md` + `references/` layout so they work across Codex, Antigravity, Cursor, Claude Code, and other Agent Skills-compatible agents.

## Get started

- **Install a single skill with any Agent**: send the prompt below to your agent and replace `paper-analysis` with the target skill directory name.

```text
Install the complete Agent Skill package at https://github.com/DreamSoul-AI/knowledge/tree/main/skills/paper-analysis into my local skills directory, keeping SKILL.md and all referenced files intact.
```

- **Shortcuts**: in Codex you can prefix with `$skill-installer`; for manual setup, clone this repo and copy the complete leaf package linked below into your agent's skills folder.
- **Full environment setup or batch updates**: start with [workspace-management](skills/workspace/workspace-management/SKILL.md), or use the direct entries under [Workspace](#workspace) and [Knowledge](#knowledge).

See [Installation and usage](<docs/Installation and usage.md>) for bootstrapping, manual setup, external Figma installation, and legacy name migration. Install complete packages and preserve personal edits; prepare external tools, accounts, and schedules as documented.

See [the source layout](skills/README.md) for category paths and installation. Category directories are navigation. Flat historical directories are compatibility copies.

## Skills

### Workspace

| Skill | Purpose | Docs |
| --- | --- | --- |
| [workspace-install](skills/workspace/workspace-install/SKILL.md) | Prepare Workspace for the first time through the existing installer | [English](skills/workspace/workspace-install/references/README.md) / [中文](skills/workspace/workspace-install/references/README_zh.md) |
| [workspace-maintenance](skills/workspace/workspace-maintenance/SKILL.md) | Coordinate workspace maintenance, template adoption and capability updates | [English](skills/workspace/workspace-maintenance/references/README.md) / [中文](skills/workspace/workspace-maintenance/references/README_zh.md) |
| [workspace-management](skills/workspace/workspace-management/SKILL.md) | Choose the Workspace and Knowledge setup or update route | [English](skills/workspace/workspace-management/references/README.md) / [中文](skills/workspace/workspace-management/references/README_zh.md) |
| [workspace-sync](skills/workspace/workspace-sync/SKILL.md) | Synchronize workspace directories and data across configured endpoints | [English](skills/workspace/workspace-sync/references/README.md) / [中文](skills/workspace/workspace-sync/references/README_zh.md) |

### Knowledge

| Skill | Purpose | Docs |
| --- | --- | --- |
| [knowledge-install](skills/knowledge/knowledge-install/SKILL.md) | Install public capabilities and prepare Workspace when access permits | [English](skills/knowledge/knowledge-install/references/README.md) / [中文](skills/knowledge/knowledge-install/references/README_zh.md) |
| [knowledge-update](skills/knowledge/knowledge-update/SKILL.md) | Update adopted skills and tools while preserving local changes | [English](skills/knowledge/knowledge-update/references/README.md) / [中文](skills/knowledge/knowledge-update/references/README_zh.md) |

### Automation

| Skill | Purpose | Docs |
| --- | --- | --- |
| [automation-install](skills/automation/automation-install/SKILL.md) | Inspect existing schedules and deploy selected automation definitions | [English](skills/automation/automation-install/references/README.md) / [中文](skills/automation/automation-install/references/README_zh.md) |

### Conversation

| Skill | Purpose | Docs |
| --- | --- | --- |
| [conversation-archive](skills/conversation/conversation-archive/SKILL.md) | Preserve original records using the supported adapter | [English](skills/conversation/conversation-archive/references/README.md) / [中文](skills/conversation/conversation-archive/references/README_zh.md) |
| [conversation-maintenance](skills/conversation/conversation-maintenance/SKILL.md) | Inspect conversation environments and verify authorized maintenance | [English](skills/conversation/conversation-maintenance/references/README.md) / [中文](skills/conversation/conversation-maintenance/references/README_zh.md) |
| [conversation-management](skills/conversation/conversation-management/SKILL.md) | Manage selected chats and route related work | [English](skills/conversation/conversation-management/references/README.md) / [中文](skills/conversation/conversation-management/references/README_zh.md) |
| [conversation-refresh](skills/conversation/conversation-refresh/SKILL.md) | Read affected workspace rules in the selected chats | [English](skills/conversation/conversation-refresh/references/README.md) / [中文](skills/conversation/conversation-refresh/references/README_zh.md) |
| [conversation-resume](skills/conversation/conversation-resume/SKILL.md) | Continue authorized work from its actual stopping point | [English](skills/conversation/conversation-resume/references/README.md) / [中文](skills/conversation/conversation-resume/references/README_zh.md) |
| [conversation-review](skills/conversation/conversation-review/SKILL.md) | Review available records, decisions and corrections | [English](skills/conversation/conversation-review/references/README.md) / [中文](skills/conversation/conversation-review/references/README_zh.md) |
| [conversation-wrap-up](skills/conversation/conversation-wrap-up/SKILL.md) | Finish authorized closeout steps, verify merges, and clean up finished branches | [English](skills/conversation/conversation-wrap-up/references/README.md) / [中文](skills/conversation/conversation-wrap-up/references/README_zh.md) |

### Agent

#### Planning

| Skill | Purpose | Docs |
| --- | --- | --- |
| [alignment](skills/agent/planning/alignment/SKILL.md) | Align goals and consequential decisions, then verify the resulting work | [English](skills/agent/planning/alignment/references/README.md) / [中文](skills/agent/planning/alignment/references/README_zh.md) |
| [brainstorm](skills/agent/planning/brainstorm/SKILL.md) | Find new ideas from experience and evidence, infer common patterns, expand possibilities, and focus by the goal | [English](skills/agent/planning/brainstorm/references/README.md) / [中文](skills/agent/planning/brainstorm/references/README_zh.md) |
| [goal-setting](skills/agent/planning/goal-setting/SKILL.md) | Define the next verifiable objective from observed gaps | [English](skills/agent/planning/goal-setting/references/README.md) / [中文](skills/agent/planning/goal-setting/references/README_zh.md) |

#### Execution

| Skill | Purpose | Docs |
| --- | --- | --- |
| [lifelong](skills/agent/execution/lifelong/SKILL.md) | Continue and verify work across turns with native Goals and a fixed native sub-agent | [English](skills/agent/execution/lifelong/references/README.md) / [中文](skills/agent/execution/lifelong/references/README_zh.md) |
| [speedup](skills/agent/execution/speedup/SKILL.md) | Choose the shortest credible delivery path and reuse valid evidence on request | [English](skills/agent/execution/speedup/references/README.md) / [中文](skills/agent/execution/speedup/references/README_zh.md) |

#### Experiment

| Skill | Purpose | Docs |
| --- | --- | --- |
| [agent-experiment](skills/agent/experiment/agent-experiment/SKILL.md) | Run bounded Agent experiments and assess observed behavior | [English](skills/agent/experiment/agent-experiment/references/README.md) / [中文](skills/agent/experiment/agent-experiment/references/README_zh.md) |

#### Coordination

| Skill | Purpose | Docs |
| --- | --- | --- |
| [agent-hub](skills/agent/coordination/agent-hub/SKILL.md) | Operate an existing Agent Hub for authorized task handoffs | [English](skills/agent/coordination/agent-hub/references/README.md) / [中文](skills/agent/coordination/agent-hub/references/README_zh.md) |
| [agent-patrol](skills/agent/coordination/agent-patrol/SKILL.md) | Review authorized ongoing work and advance the next verifiable stage | [English](skills/agent/coordination/agent-patrol/references/README.md) / [中文](skills/agent/coordination/agent-patrol/references/README_zh.md) |
| [multi-agent](skills/agent/coordination/multi-agent/SKILL.md) | Coordinate Agents and adapt roles as needed | [English](skills/agent/coordination/multi-agent/references/README.md) / [中文](skills/agent/coordination/multi-agent/references/README_zh.md) |

#### Learning

| Skill | Purpose | Docs |
| --- | --- | --- |
| [learn](skills/agent/rsi/learn/SKILL.md) | Turn work evidence and feedback into reusable practices, retaining cases and adoption status | [English](skills/agent/rsi/learn/references/README.md) / [中文](skills/agent/rsi/learn/references/README_zh.md) |
| [lexicon](skills/agent/rsi/lexicon/SKILL.md) | Resolve ambiguous names and maintain scoped dictionaries of canonical terms | [English](skills/agent/rsi/lexicon/references/README.md) / [中文](skills/agent/rsi/lexicon/references/README_zh.md) |

### Work

Browse complete packages by [records](skills/work/records/README.md), [tasks](skills/work/tasks/README.md), [information](skills/work/information/README.md) and [communication](skills/work/communication/README.md).

| Skill | Purpose | Docs |
| --- | --- | --- |
| [document-sync](skills/work/information/document-sync/SKILL.md) | Sync selected documents with baseline and conflict checks; Feishu supported | [English](skills/work/information/document-sync/references/README.md) / [中文](skills/work/information/document-sync/references/README_zh.md) |
| [general-search](skills/work/information/general-search/SKILL.md) | Research technologies, tools and engineering practices | [English](skills/work/information/general-search/references/README.md) / [中文](skills/work/information/general-search/references/README_zh.md) |
| [personal-log](skills/work/records/personal-log/SKILL.md) | Maintain an authorized log using user-confirmed configuration, preserving manual edits | [English](skills/work/records/personal-log/references/README.md) / [中文](skills/work/records/personal-log/references/README_zh.md) |
| [project-progress-sync](skills/work/tasks/project-progress-sync/SKILL.md) | Reconcile logs and tasks, then synchronize authorized progress changes | [English](skills/work/tasks/project-progress-sync/references/README.md) / [中文](skills/work/tasks/project-progress-sync/references/README_zh.md) |
| [todo-collection](skills/work/tasks/todo-collection/SKILL.md) | Reconcile authorized sources into traceable, deduplicated task candidates | [English](skills/work/tasks/todo-collection/references/README.md) / [中文](skills/work/tasks/todo-collection/references/README_zh.md) |
| [work-message](skills/work/communication/work-message/SKILL.md) | Prepare board-specific work messages and deliver as authorized | [English](skills/work/communication/work-message/references/README.md) / [中文](skills/work/communication/work-message/references/README_zh.md) |
| [work-summary](skills/work/records/work-summary/SKILL.md) | Consolidate results, evidence and unfinished work | [English](skills/work/records/work-summary/references/README.md) / [中文](skills/work/records/work-summary/references/README_zh.md) |
| [work-wrap-up](skills/work/tasks/work-wrap-up/SKILL.md) | Complete authorized closeout and preserve blocked handoffs | [English](skills/work/tasks/work-wrap-up/references/README.md) / [中文](skills/work/tasks/work-wrap-up/references/README_zh.md) |

### Meeting

| Skill | Purpose | Docs |
| --- | --- | --- |
| [meeting-archive](skills/meeting/meeting-archive/SKILL.md) | Reuse existing results and archive calendar meetings by ownership | [English](skills/meeting/meeting-archive/references/README.md) / [中文](skills/meeting/meeting-archive/references/README_zh.md) |
| [meeting-background](skills/meeting/meeting-background/SKILL.md) | Prepare an author’s meeting background using configured sources and presentation preferences | [English](skills/meeting/meeting-background/references/README.md) / [中文](skills/meeting/meeting-background/references/README_zh.md) |
| [meeting-minutes](skills/meeting/meeting-minutes/SKILL.md) | Summarize meetings using supplied material and rules | [English](skills/meeting/meeting-minutes/references/README.md) / [中文](skills/meeting/meeting-minutes/references/README_zh.md) |

### Google

| Skill | Purpose | Docs |
| --- | --- | --- |
| [antigravity-cli](skills/google/antigravity/antigravity-cli/SKILL.md) | Dispatch and resume authorized CLI tasks; verify adopted desktop bridge handoffs | [English](skills/google/antigravity/antigravity-cli/references/README.md) / [中文](skills/google/antigravity/antigravity-cli/references/README_zh.md) |
| [antigravity-setup](skills/google/antigravity/antigravity-setup/SKILL.md) | Prepare App/CLI, Windows entry points, authentication and MCP verification | [English](skills/google/antigravity/antigravity-setup/references/README.md) / [中文](skills/google/antigravity/antigravity-setup/references/README_zh.md) |
| [colab](skills/google/colab/SKILL.md) | Run scripts in authorized Colab sessions, retrieve outputs and verify shutdown | [English](skills/google/colab/references/README.md) / [中文](skills/google/colab/references/README_zh.md) |

### Lark

| Skill | Purpose | Docs |
| --- | --- | --- |
| [lark-auth-reuse](skills/lark/lark-auth-reuse/SKILL.md) | Reuse existing Feishu authorization across chats and diagnose execution-identity differences | [English](skills/lark/lark-auth-reuse/references/README.md) / [中文](skills/lark/lark-auth-reuse/references/README_zh.md) |
| [lark-collection](skills/lark/lark-collection/SKILL.md) | Collect configured Lark information into a local inbox with changes, read status and source checkpoints; hand reviewed actions to todo-collection | [English](skills/lark/lark-collection/references/README.md) / [中文](skills/lark/lark-collection/references/README_zh.md) |
| [lark-comment-review](skills/lark/lark-comment-review/SKILL.md) | Review complete document comment threads, draft evidence-backed answers and recover reply state | [English](skills/lark/lark-comment-review/references/README.md) / [中文](skills/lark/lark-comment-review/references/README_zh.md) |

### Grok

| Skill | Purpose | Docs |
| --- | --- | --- |
| [grok-bot](skills/grok-bot/SKILL.md) | Query bots, inspect sessions and send authorized messages via Grok Bot CLI or MCP | [English](skills/grok-bot/references/README.md) / [中文](skills/grok-bot/references/README_zh.md) |
| [grok-build](skills/grok-build/SKILL.md) | Delegate, resume, upgrade, and verify work via standalone Grok Build CLI (including merged cursor-agent compatibility) | [English](skills/grok-build/references/README.md) / [中文](skills/grok-build/references/README_zh.md) |

### System

| Platform | Skill | Purpose | Docs |
| --- | --- | --- | --- |
| Windows | [cpu-memory-cleanup](https://github.com/DreamSoul-AI/cpu-memory-cleanup) | Read local memory/processes and perform explicitly authorized working-set maintenance. Product-owned skill/runtime; released CLI remains available. [MCP candidate and adoption](<docs/Installation and usage.md#cpu-memory-cleanup>). [Release](https://github.com/DreamSoul-AI/cpu-memory-cleanup/releases/tag/v0.5.2) | [English](https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/main/docs/agent-skill/README.md) / [中文](https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/main/docs/agent-skill/README_zh.md) |
| Windows | [disk-cleanup](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/skills/disk-cleanup/SKILL.md) | Windows disk inventory and targeted cleanup previews. The scoped Agent CLI is available from source. Release package pending. | [English](<docs/Installation and usage.md#disk-cleanup>) / [中文](docs/安装与使用.md#磁盘清理-disk-cleanup) |

See [skill ownership and local variants](docs/Skill%20source%20ownership.md) for external product-repo skills and retired legacy names.

### Product

[Product Research](skills/product/README.md) combines three independent steps. Discover products, try selected candidates and analyze the evidence, or start with the materials you have.

| Skill | Purpose | Docs |
| --- | --- | --- |
| [aios-ux-draft](skills/product/aios-ux-draft/SKILL.md) | Experimental. Draft Figma screens, verify offline replays and archive confirmed work privately | [English](skills/product/aios-ux-draft/references/README.md) / [中文](skills/product/aios-ux-draft/references/README_zh.md) |
| [feature-design](skills/product/feature-design/SKILL.md) | Design user flows and acceptance criteria, write editable Figma prototypes and verify the result | [English](skills/product/feature-design/references/README.md) / [中文](skills/product/feature-design/references/README_zh.md) |
| [product-analysis](skills/product/product-analysis/SKILL.md) | Analyze existing trial evidence, product mechanisms and design tradeoffs | [English](skills/product/product-analysis/references/README.md) / [中文](skills/product/product-analysis/references/README_zh.md) |
| [product-search](skills/product/product-search/SKILL.md) | Find competitors and alternatives by task, product or channel and verify access routes | [English](skills/product/product-search/references/README.md) / [中文](skills/product/product-search/references/README_zh.md) |
| [product-trial](skills/product/product-trial/SKILL.md) | Try products through setup, actual use and follow-up checks; measure interaction effort when requested | [English](skills/product/product-trial/references/README.md) / [中文](skills/product/product-trial/references/README_zh.md) |

### Design

| Platform | Skill | Purpose | Docs |
| --- | --- | --- | --- |
| Figma | [figma-design](https://github.com/DreamSoul-AI/figma-design/blob/main/src/figma-design/SKILL.md) | Reconstruct editable designs from frontend code and verify prototype outcomes (external repo, [latest release](https://github.com/DreamSoul-AI/figma-design/releases/latest), repo access required) | [English](<docs/Installation and usage.md>) / [中文](docs/安装与使用.md) |

### R&D

#### Research

| Skill | Purpose | Docs |
| --- | --- | --- |
| [literature-search](skills/research/literature-search/SKILL.md) | Search academic literature, synthesize reviews and reusable research assets | [English](skills/research/literature-search/references/README.md) / [中文](skills/research/literature-search/references/README_zh.md) |
| [paper-analysis](skills/research/paper-analysis/SKILL.md) | Critical reading of selected papers | [English](skills/research/paper-analysis/references/README.md) / [中文](skills/research/paper-analysis/references/README_zh.md) |
| [paper-intake](skills/research/paper-intake/SKILL.md) | Verify and file selected papers, reconcile indexes and hand off configured sync targets | [English](skills/research/paper-intake/references/README.md) / [中文](skills/research/paper-intake/references/README_zh.md) |
| [research-plan](skills/research/research-plan/SKILL.md) | Research ideas, study plans, and experiment protocols | [English](skills/research/research-plan/references/README.md) / [中文](skills/research/research-plan/references/README_zh.md) |

#### Development

Source packages are grouped by [code](skills/development/code/README.md), [environment](skills/development/environment/README.md), [repository](skills/development/repository/README.md) and [deployment](skills/development/deployment/README.md); testing is maintained in the external repository linked below.

| Skill | Purpose | Docs |
| --- | --- | --- |
| [code-analysis](skills/development/code/code-analysis/SKILL.md) | Deliver separate architecture and source-structure reports from the same code version | [English](skills/development/code/code-analysis/references/README.md) / [中文](skills/development/code/code-analysis/references/README_zh.md) |
| [code-design](skills/development/code/code-design/SKILL.md) | Design target responsibilities and file layout, with tradeoffs and acceptance checks | [English](skills/development/code/code-design/references/README.md) / [中文](skills/development/code/code-design/references/README_zh.md) |
| [development-plan](skills/development/code/development-plan/SKILL.md) | Plan verifiable software development stages, acceptance checks and handoffs | [English](skills/development/code/development-plan/references/README.md) / [中文](skills/development/code/development-plan/references/README_zh.md) |
| [filescan](skills/development/code/filescan/SKILL.md) | Build or reuse source evidence tables for code analysis and changes to existing systems | [English](skills/development/code/filescan/references/README.md) / [中文](skills/development/code/filescan/references/README_zh.md) |
| [GitHub maintenance](skills/development/repository/github-maintenance/SKILL.md) | Act on summaries, repair code and configuration, and close out repository work | [English](skills/development/repository/github-maintenance/references/README.md) / [中文](skills/development/repository/github-maintenance/references/README_zh.md) |
| [github-summary](skills/development/repository/github-summary/SKILL.md) | Receive versioned Learnings and consolidate them by recipient | [English](skills/development/repository/github-summary/references/README.md) / [中文](skills/development/repository/github-summary/references/README_zh.md) |
| [public-website-deployment](skills/development/deployment/public-website-deployment/SKILL.md) | Deploy and update static sites, manage domains and migrations | [English](skills/development/deployment/public-website-deployment/references/README.md) / [中文](skills/development/deployment/public-website-deployment/references/README_zh.md) |
| [python-environment](skills/development/environment/python-environment/SKILL.md) | Inspect, prepare and troubleshoot Python environments | [English](skills/development/environment/python-environment/references/README.md) / [中文](skills/development/environment/python-environment/references/README_zh.md) |
| [repository-setup](skills/development/repository/repository-setup/SKILL.md) | Set up a repository from its purpose through templates, local initialization and a verified first delivery | [English](skills/development/repository/repository-setup/references/README.md) / [中文](skills/development/repository/repository-setup/references/README_zh.md) |
| [testing](https://github.com/DreamSoul-AI/testing/blob/main/skills/testing/SKILL.md) | Plan and run project tests across Web, APIs, CLI and offline workflows, with evidence and reports (external repository, access required) | [English](https://github.com/DreamSoul-AI/testing/blob/main/docs/testing-install.en.md) / [中文](https://github.com/DreamSoul-AI/testing/blob/main/skills/testing/INSTALL.md) |

### Management

| Skill | Purpose | Docs |
| --- | --- | --- |
| [recruitment-plan](skills/hr/recruitment/recruitment-plan/SKILL.md) | Prepare channel copy, start conditions and the recruiting handoff | [English](skills/hr/recruitment/recruitment-plan/references/README.md) / [中文](skills/hr/recruitment/recruitment-plan/references/README_zh.md) |
| [recruitment-posting](skills/hr/recruitment/recruitment-posting/SKILL.md) | Draft a candidate-facing job posting in the team's current format | [English](skills/hr/recruitment/recruitment-posting/references/README.md) / [中文](skills/hr/recruitment/recruitment-posting/references/README_zh.md) |
| [recruitment-research](skills/hr/recruitment/recruitment-research/SKILL.md) | Research comparable jobs, compensation and channels with traceable evidence | [English](skills/hr/recruitment/recruitment-research/references/README.md) / [中文](skills/hr/recruitment/recruitment-research/references/README_zh.md) |

### Finance

| Skill | Purpose | Docs |
| --- | --- | --- |
| [investment-research](skills/finance/investment-research/SKILL.md) | Screen company evidence, delivery and buyer demand, and prepare targeted diligence questions | [English](skills/finance/investment-research/references/README.md) / [中文](skills/finance/investment-research/references/README_zh.md) |

## Tools

Standalone CLI helpers and shared resource connectors referenced by skills or used directly.

| Platform | Tool | Purpose | Docs |
| --- | --- | --- | --- |
| Codex / VS Code / Windows | [codex-vscode-windows-notify](tools/codex-vscode-windows-notify/) | Native Windows notifications for Codex turns in VS Code | [English](tools/codex-vscode-windows-notify/README.md) / [中文](tools/codex-vscode-windows-notify/README_zh.md) |
| Grok Bot | [grok-bot-cli](tools/grok-bot-cli/) | Launch the locally installed upstream CLI | [English](tools/grok-bot-cli/README.md) / [中文](tools/grok-bot-cli/README_zh.md) |
| Local filesystem | [shared-repository-resources](tools/shared-repository-resources/) | Reuse configurable directory resources; new examples use `shared/` storage and `.shared/` entries | [English](tools/shared-repository-resources/README.md) / [中文](tools/shared-repository-resources/README_zh.md) |
| Windows | [disk-cleanup](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/README.md#使用) | Inspect disk usage and review cleanup candidates. Source setup is available. | [English](<docs/Installation and usage.md#disk-cleanup>) / [中文](docs/安装与使用.md#磁盘清理-disk-cleanup) |
| Xiaomi Notes | [xiaomi-note](tools/xiaomi-note/) | Manage monthly checklists and quick notes with Xiaomi Cloud sync | [English](tools/xiaomi-note/README.md) / [中文](tools/xiaomi-note/README_zh.md) |

## Automations

The [automation index](automations/README.md) maintains available definitions, configuration and validation scope in one place. Use [automation-install](skills/automation/automation-install/SKILL.md) for first adoption. A repository definition does not mean a task is enabled in the user's environment.

| Automation | Purpose | Docs |
| --- | --- | --- |
| [scheduled-conversation-maintenance](automations/scheduled-conversation-maintenance/prompt.md) | Check conversation associations and environment state within the selected scope | [English](automations/scheduled-conversation-maintenance/README.md) / [中文](automations/scheduled-conversation-maintenance/README_zh.md) |
| [scheduled-email-summary](automations/scheduled-email-summary/prompt.md) | Summarize mail requiring action, follow-up and awareness | [English](automations/scheduled-email-summary/README.md) / [中文](automations/scheduled-email-summary/README_zh.md) |
| [scheduled-github-summary](automations/scheduled-github-summary/prompt.md) | Review repository changes, PRs and checks, then continue authorized maintenance | [English](automations/scheduled-github-summary/README.md) / [中文](automations/scheduled-github-summary/README_zh.md) |
| [scheduled-learning](automations/scheduled-learning/prompt.md) | Curate reusable lessons from configured sources and retain their evidence | [English](automations/scheduled-learning/README.md) / [中文](automations/scheduled-learning/README_zh.md) |
| [scheduled-lexicon](automations/scheduled-lexicon/prompt.md) | Maintain project, repository and personal glossaries | [English](automations/scheduled-lexicon/README.md) / [中文](automations/scheduled-lexicon/README_zh.md) |
| [scheduled-meeting-background](automations/scheduled-meeting-background/prompt.md) | Prepare the configured author’s background section for a meeting | [English](automations/scheduled-meeting-background/README.md) / [中文](automations/scheduled-meeting-background/README_zh.md) |
| [scheduled-meeting-summary](automations/scheduled-meeting-summary/prompt.md) | Organize completed meeting records and summaries, reusing existing results | [English](automations/scheduled-meeting-summary/README.md) / [中文](automations/scheduled-meeting-summary/README_zh.md) |
| [scheduled-work-summary](automations/scheduled-work-summary/prompt.md) | Draft work summaries for a configured reporting period | [English](automations/scheduled-work-summary/README.md) / [中文](automations/scheduled-work-summary/README_zh.md) |
| [scheduled-workspace-sync](automations/scheduled-workspace-sync/prompt.md) | Update adopted workspace rules and capabilities within the configured scope | [English](automations/scheduled-workspace-sync/README.md) / [中文](automations/scheduled-workspace-sync/README_zh.md) |

## Maintenance

[Repository conventions](REPO.md) · [Documentation](docs/README.md).

## License

[Apache-2.0](LICENSE) · © 2026 DreamSoul.
