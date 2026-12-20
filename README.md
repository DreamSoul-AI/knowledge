# DreamSoul Knowledge

**English** | [**中文**](README_zh.md)

Open, reusable **Agent Skills**, standalone **Tools**, and **Automation** definitions. Built around the standard `SKILL.md` + `references/` layout so they work across Codex, Antigravity, Cursor, Claude Code, and other Agent Skills-compatible agents.

## Get started

- **Install a single skill with any Agent**: send the prompt below to your agent and replace `paper-analysis` with the target skill directory name.

```text
Install the complete Agent Skill package at https://github.com/DreamSoul-AI/knowledge/tree/main/skills/paper-analysis into my local skills directory, keeping SKILL.md and all referenced files intact.
```

- **Shortcuts**: in Codex you can prefix with `$skill-installer`; for manual setup, clone this repo and copy the full `skills/<skill-name>/` directory into your agent's skills folder.
- **Full environment setup or batch updates**: start with [workspace-management](skills/workspace-management/SKILL.md), or use the direct entries under [Setup and installation](#setup-and-installation).

See [Installation and usage](<docs/Installation and usage.md>) for bootstrapping, manual setup, external Figma installation, and legacy name migration. Install complete packages and preserve personal edits; prepare external tools, accounts, and schedules as documented.

## Overview

| **Group** | **Category** | **Scope** | **Count** |
| --- | --- | --- | --- |
| General | [Setup and installation](#setup-and-installation) | Workspace bootstrap, Knowledge install/update, automation setup | 6 |
| General | [Conversations and Agents](#conversations-and-agents) | Conversation lifecycle (`conversation-wrap-up`), multi-agent ops, learning & lexicon | 16 |
| General | [Platform integrations and system](#platform-integrations-and-system) | Platform integrations (Antigravity, Feishu, Google Colab, Grok) & hardware/system management | 10 |
| Departments | [Product](#product) | Product & project management (meetings, progress, summaries), Design (Figma) | 10 |
| Departments | [R&D](#rd) | Research (search, literature, papers, study plans) & Engineering (code, repos, runtime) | 16 |
| Departments | [Management](#management) | HR & Recruiting; extensible to admin, finance, and legal | 3 |

## General skills

### Setup and installation

| **Skill** | **Purpose** | **Docs** |
| --- | --- | --- |
| [automation-install](skills/automation-install/SKILL.md) | Inspect existing schedules and deploy selected automation definitions | [English](skills/automation-install/references/README.md) / [中文](skills/automation-install/references/README_zh.md) |
| [knowledge-install](skills/knowledge/knowledge-install/SKILL.md) | Install public capabilities and prepare Workspace when access permits | [English](skills/knowledge/knowledge-install/references/README.md) / [中文](skills/knowledge/knowledge-install/references/README_zh.md) |
| [knowledge-update](skills/knowledge/knowledge-update/SKILL.md) | Update adopted skills and tools while preserving local changes | [English](skills/knowledge/knowledge-update/references/README.md) / [中文](skills/knowledge/knowledge-update/references/README_zh.md) |
| [workspace-install](skills/workspace-install/SKILL.md) | Prepare Workspace for the first time through the existing installer | [English](skills/workspace-install/references/README.md) / [中文](skills/workspace-install/references/README_zh.md) |
| [workspace-management](skills/workspace-management/SKILL.md) | Choose the Workspace and Knowledge setup or update route | [English](skills/workspace-management/references/README.md) / [中文](skills/workspace-management/references/README_zh.md) |
| [workspace-sync](skills/workspace-sync/SKILL.md) | Merge workspace rules and hand off adopted-capability updates and configured document sync | [English](skills/workspace-sync/references/README.md) / [中文](skills/workspace-sync/references/README_zh.md) |

### Conversations and Agents

#### Conversations

| **Skill** | **Purpose** | **Docs** |
| --- | --- | --- |
| [conversation-archive](skills/conversation-archive/SKILL.md) | Preserve original records using the supported adapter | [English](skills/conversation-archive/references/README.md) / [中文](skills/conversation-archive/references/README_zh.md) |
| [conversation-maintenance](skills/conversation-maintenance/SKILL.md) | Inspect conversation environments and verify authorized maintenance | [English](skills/conversation-maintenance/references/README.md) / [中文](skills/conversation-maintenance/references/README_zh.md) |
| [conversation-management](skills/conversation-management/SKILL.md) | Manage selected chats and route related work | [English](skills/conversation-management/references/README.md) / [中文](skills/conversation-management/references/README_zh.md) |
| [conversation-refresh](skills/conversation-refresh/SKILL.md) | Read affected workspace rules in the selected chats | [English](skills/conversation-refresh/references/README.md) / [中文](skills/conversation-refresh/references/README_zh.md) |
| [conversation-resume](skills/conversation-resume/SKILL.md) | Continue authorized work from its actual stopping point | [English](skills/conversation-resume/references/README.md) / [中文](skills/conversation-resume/references/README_zh.md) |
| [conversation-review](skills/conversation-review/SKILL.md) | Review available records, decisions and corrections | [English](skills/conversation-review/references/README.md) / [中文](skills/conversation-review/references/README_zh.md) |
| [conversation-wrap-up](skills/conversation-wrap-up/SKILL.md) | Finish authorized closeout steps, verify merges, and clean up finished branches | [English](skills/conversation-wrap-up/references/README.md) / [中文](skills/conversation-wrap-up/references/README_zh.md) |

#### Agent coordination and memory

| **Skill** | **Purpose** | **Docs** |
| --- | --- | --- |
| [alignment](skills/alignment/SKILL.md) | Align goals and consequential decisions, then verify the resulting work | [English](skills/alignment/references/README.md) / [中文](skills/alignment/references/README_zh.md) |
| [agent-experiment](skills/agent/experiment/agent-experiment/SKILL.md) | Run bounded Agent experiments and assess observed behavior | [English](skills/agent/experiment/agent-experiment/references/README.md) / [中文](skills/agent/experiment/agent-experiment/references/README_zh.md) |
| [agent-hub](skills/agent/coordination/agent-hub/SKILL.md) | Operate an existing Agent Hub for authorized task handoffs | [English](skills/agent/coordination/agent-hub/references/README.md) / [中文](skills/agent/coordination/agent-hub/references/README_zh.md) |
| [agent-patrol](skills/agent-patrol/SKILL.md) | Review authorized ongoing work and advance the next verifiable stage | [English](skills/agent-patrol/references/README.md) / [中文](skills/agent-patrol/references/README_zh.md) |
| [goal-setting](skills/goal-setting/SKILL.md) | Define the next verifiable objective from observed gaps | [English](skills/goal-setting/references/README.md) / [中文](skills/goal-setting/references/README_zh.md) |
| [learn](skills/agent/rsi/learn/SKILL.md) | Turn work evidence and feedback into reusable practices, retaining cases and adoption status | [English](skills/agent/rsi/learn/references/README.md) / [中文](skills/agent/rsi/learn/references/README_zh.md) |
| [lexicon](skills/lexicon/SKILL.md) | Resolve ambiguous names and maintain scoped dictionaries of canonical terms | [English](skills/lexicon/references/README.md) / [中文](skills/lexicon/references/README_zh.md) |
| [lifelong](skills/lifelong/SKILL.md) | Continue and verify work across turns with native Goals and a fixed native sub-agent | [English](skills/lifelong/references/README.md) / [中文](skills/lifelong/references/README_zh.md) |
| [multi-agent](skills/multi-agent/SKILL.md) | Coordinate Agents and adapt roles as needed | [English](skills/multi-agent/references/README.md) / [中文](skills/multi-agent/references/README_zh.md) |

### Platform integrations and system

#### Platform integrations

| **Platform** | **Skill** | **Purpose** | **Docs** |
| --- | --- | --- | --- |
| Antigravity | [antigravity-cli](skills/google/antigravity-cli/SKILL.md) | Dispatch and resume authorized CLI tasks; verify adopted desktop bridge handoffs | [English](skills/google/antigravity-cli/references/README.md) / [中文](skills/google/antigravity-cli/references/README_zh.md) |
| Antigravity | [antigravity-setup](skills/google/antigravity-setup/SKILL.md) | Prepare App/CLI, Windows entry points, authentication and MCP verification | [English](skills/google/antigravity-setup/references/README.md) / [中文](skills/google/antigravity-setup/references/README_zh.md) |
| Feishu | [document-sync](skills/work/document-sync/SKILL.md) | Sync selected documents with baseline and conflict checks; Feishu supported | [English](skills/work/document-sync/references/README.md) / [中文](skills/work/document-sync/references/README_zh.md) |
| Feishu | [lark-auth-reuse](skills/lark/lark-auth-reuse/SKILL.md) | Reuse existing Feishu authorization across chats and diagnose execution-identity differences | [English](skills/lark/lark-auth-reuse/references/README.md) / [中文](skills/lark/lark-auth-reuse/references/README_zh.md) |
| Google Colab | [colab](skills/google/colab/SKILL.md) | Run scripts in authorized Colab sessions, retrieve outputs and verify shutdown | [English](skills/google/colab/references/README.md) / [中文](skills/google/colab/references/README_zh.md) |
| Grok | [grok](skills/grok/SKILL.md) | Choose Grok Bot or the standalone Grok Build CLI; resume tasks and verify actual results | [English](skills/grok/references/README.md) / [中文](skills/grok/references/README_zh.md) |
| Grok | [grok-bot](skills/grok-bot/SKILL.md) | Query bots, inspect sessions and send authorized messages via Grok Bot CLI or MCP | [English](skills/grok-bot/references/README.md) / [中文](skills/grok-bot/references/README_zh.md) |
| Grok | [grok-build](skills/grok-build/SKILL.md) | Delegate, resume, upgrade, and verify work via standalone Grok Build CLI (including merged cursor-agent compatibility) | [English](skills/grok-build/references/README.md) / [中文](skills/grok-build/references/README_zh.md) |

#### Hardware and system management

| **Platform** | **Skill** | **Purpose** | **Docs** |
| --- | --- | --- | --- |
| Windows | [cpu-memory-cleanup](https://github.com/DreamSoul-AI/cpu-memory-cleanup) | Complete skill, runtime and packages maintained in the product repository. [Release](https://github.com/DreamSoul-AI/cpu-memory-cleanup/releases/tag/v0.5.2) | [English](https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/main/docs/agent-skill/README.md) / [中文](https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/main/docs/agent-skill/README_zh.md) |
| Windows | [disk-cleanup](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/skills/disk-cleanup/SKILL.md) | Windows disk inventory and targeted cleanup previews. The scoped Agent CLI is available from source. Release package pending. | [English](<docs/Installation and usage.md#disk-cleanup>) / [中文](docs/安装与使用.md#磁盘清理-disk-cleanup) |

See [skill ownership and local variants](docs/Skill%20source%20ownership.md) for external product-repo skills and retired legacy names.

## Department skills

### Product

#### Product and project management

| **Skill** | **Purpose** | **Docs** |
| --- | --- | --- |
| [calendar-meeting-archive](skills/calendar-meeting-archive/SKILL.md) | Reuse existing results and archive calendar meetings by ownership | [English](skills/calendar-meeting-archive/references/README.md) / [中文](skills/calendar-meeting-archive/references/README_zh.md) |
| [meeting-minutes](skills/meeting-minutes/SKILL.md) | Summarize meetings using supplied material and rules | [English](skills/meeting-minutes/references/README.md) / [中文](skills/meeting-minutes/references/README_zh.md) |
| [product-usability-test](skills/product-usability-test/SKILL.md) | Run role-based product trials, check feature coverage and analyze usability evidence | [English](skills/product-usability-test/references/README.md) / [中文](skills/product-usability-test/references/README_zh.md) |
| [project-progress-sync](skills/work/project-progress-sync/SKILL.md) | Reconcile logs and tasks, then synchronize authorized progress changes | [English](skills/work/project-progress-sync/references/README.md) / [中文](skills/work/project-progress-sync/references/README_zh.md) |
| [todo-collection](skills/todo-collection/SKILL.md) | Reconcile authorized sources into traceable, deduplicated task candidates | — |
| [work-message](skills/work/work-message/SKILL.md) | Prepare board-specific work messages and deliver as authorized | [English](skills/work/work-message/references/README.md) / [中文](skills/work/work-message/references/README_zh.md) |
| [work-summary](skills/work/work-summary/SKILL.md) | Consolidate results, evidence and unfinished work | [English](skills/work/work-summary/references/README.md) / [中文](skills/work/work-summary/references/README_zh.md) |
| [work-wrap-up](skills/work-wrap-up/SKILL.md) | Complete authorized closeout and preserve blocked handoffs | [English](skills/work-wrap-up/references/README.md) / [中文](skills/work-wrap-up/references/README_zh.md) |
| [personal-log](skills/personal-log/SKILL.md) | Maintain an authorized log using user-confirmed configuration, preserving manual edits | [English](skills/personal-log/references/README.md) / [中文](skills/personal-log/references/README_zh.md) |

#### Design

| **Platform** | **Skill** | **Purpose** | **Docs** |
| --- | --- | --- | --- |
| Figma | [figma-design](https://github.com/DreamSoul-AI/figma/blob/main/src/figma-design/SKILL.md) | Reconstruct editable designs from frontend code and verify prototype outcomes (external repo, [latest release](https://github.com/DreamSoul-AI/figma/releases/latest), repo access required) | [English](<docs/Installation and usage.md>) / [中文](docs/安装与使用.md) |

### R&D

#### Research

| **Skill** | **Purpose** | **Docs** |
| --- | --- | --- |
| [brainstorm](skills/brainstorm/SKILL.md) | Find new ideas from experience and evidence, infer common patterns, expand possibilities, and focus by the goal | [English](skills/brainstorm/references/README.md) / [中文](skills/brainstorm/references/README_zh.md) |
| [general-search](skills/work/general-search/SKILL.md) | Research technologies, tools and engineering practices | [English](skills/work/general-search/references/README.md) / [中文](skills/work/general-search/references/README_zh.md) |
| [literature-search](skills/research/literature-search/SKILL.md) | Search academic literature, synthesize reviews and reusable research assets | [English](skills/research/literature-search/references/README.md) / [中文](skills/research/literature-search/references/README_zh.md) |
| [paper-analysis](skills/research/paper-analysis/SKILL.md) | Critical reading of selected papers | [English](skills/research/paper-analysis/references/README.md) / [中文](skills/research/paper-analysis/references/README_zh.md) |
| [paper-intake](skills/research/paper-intake/SKILL.md) | Verify and file selected papers, reconcile indexes and hand off configured sync targets | [English](skills/research/paper-intake/references/README.md) / [中文](skills/research/paper-intake/references/README_zh.md) |
| [research-plan](skills/research/research-plan/SKILL.md) | Research ideas, study plans, and experiment protocols | [English](skills/research/research-plan/references/README.md) / [中文](skills/research/research-plan/references/README_zh.md) |

#### Engineering

| **Skill** | **Purpose** | **Docs** |
| --- | --- | --- |
| [code-analysis](skills/code-analysis/SKILL.md) | Deliver separate architecture and source-structure reports from the same code version | [English](skills/code-analysis/references/README.md) / [中文](skills/code-analysis/references/README_zh.md) |
| [code-design](skills/code-design/SKILL.md) | Design target responsibilities and file layout, with tradeoffs and acceptance checks | [English](skills/code-design/references/README.md) / [中文](skills/code-design/references/README_zh.md) |
| [development-plan](skills/development-plan/SKILL.md) | Plan verifiable software development stages, acceptance checks and handoffs | [English](skills/development-plan/references/README.md) / [中文](skills/development-plan/references/README_zh.md) |
| [filescan](skills/filescan/SKILL.md) | Build or reuse source evidence tables for code analysis and changes to existing systems | [English](skills/filescan/references/README.md) / [中文](skills/filescan/references/README_zh.md) |
| [github-summary](skills/github-summary/SKILL.md) | Receive versioned Learnings and consolidate them by recipient | [English](skills/github-summary/references/README.md) / [中文](skills/github-summary/references/README_zh.md) |
| [GitHub maintenance](skills/github-maintenance/SKILL.md) | Act on summaries, repair code and configuration, and close out repository work | [English](skills/github-maintenance/references/README.md) / [中文](skills/github-maintenance/references/README_zh.md) |
| [public-website-deployment](skills/public-website-deployment/SKILL.md) | Deploy and update static sites, manage domains and migrations | [English](skills/public-website-deployment/references/README.md) / [中文](skills/public-website-deployment/references/README_zh.md) |
| [python-environment](skills/python-environment/SKILL.md) | Inspect, prepare and troubleshoot Python environments | [English](skills/python-environment/references/README.md) / [中文](skills/python-environment/references/README_zh.md) |
| [repository-setup](skills/engineering/repository-setup/SKILL.md) | Set up a repository from its purpose through templates, local initialization and a verified first delivery | [English](skills/engineering/repository-setup/references/README.md) / [中文](skills/engineering/repository-setup/references/README_zh.md) |

#### External project testing

| **Platform** | **Skill** | **Purpose** | **Docs** |
| --- | --- | --- | --- |
| Browser | [browser-test](https://github.com/DreamSoul-AI/testing-system/blob/main/skills/browser-test/SKILL.md) | Verify browser behavior in project tests (external repository, access required) | [Installation and use](https://github.com/DreamSoul-AI/testing-system/blob/main/skills/browser-test/INSTALL.md) |

### Management

#### HR & Recruiting

| **Skill** | **Purpose** | **Docs** |
| --- | --- | --- |
| [recruitment-plan](skills/recruitment-plan/SKILL.md) | Prepare channel copy, start conditions and the recruiting handoff | [English](skills/recruitment-plan/references/README.md) / [中文](skills/recruitment-plan/references/README_zh.md) |
| [recruitment-posting](skills/recruitment-posting/SKILL.md) | Draft a candidate-facing job posting in the team's current format | [English](skills/recruitment-posting/references/README.md) / [中文](skills/recruitment-posting/references/README_zh.md) |
| [recruitment-research](skills/recruitment-research/SKILL.md) | Research comparable jobs, compensation and channels with traceable evidence | [English](skills/recruitment-research/references/README.md) / [中文](skills/recruitment-research/references/README_zh.md) |

## Tools

Standalone CLI helpers and shared resource connectors referenced by skills or used directly.

| **Platform** | **Tool** | **Purpose** | **Docs** |
| --- | --- | --- | --- |
| Codex / VS Code / Windows | [codex-vscode-windows-notify](tools/codex-vscode-windows-notify/) | Native Windows notifications for Codex turns in VS Code | [English](tools/codex-vscode-windows-notify/README.md) / [中文](tools/codex-vscode-windows-notify/README_zh.md) |
| Grok Bot | [grok-bot-cli](tools/grok-bot-cli/) | Launch the locally installed upstream CLI | [English](tools/grok-bot-cli/README.md) / [中文](tools/grok-bot-cli/README_zh.md) |
| Local filesystem | [shared-repository-resources](tools/shared-repository-resources/) | Reuse configurable directory resources; new examples use `shared/` storage and `.shared/` entries | [English](tools/shared-repository-resources/README.md) / [中文](tools/shared-repository-resources/README_zh.md) |
| Windows | [disk-cleanup](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/README.md#使用) | Inspect disk usage and review cleanup candidates. Source setup is available. | [English](<docs/Installation and usage.md#disk-cleanup>) / [中文](docs/安装与使用.md#磁盘清理-disk-cleanup) |
| Xiaomi Notes | [xiaomi-note](tools/xiaomi-note/) | Manage monthly checklists and quick notes with Xiaomi Cloud sync | [English](tools/xiaomi-note/README.md) / [中文](tools/xiaomi-note/README_zh.md) |

## Automations

The [automation index](automations/README.md) maintains available definitions, configuration and validation scope in one place. Use [automation-install](skills/automation-install/SKILL.md) for first adoption. A repository definition does not mean a task is enabled in the user's environment.

## Maintenance and license

[Repository conventions](REPO.md) · [Documentation standard](<docs/knowledge 文档规范.md>) · [Documentation index](docs/README.md) · [MIT license](LICENSE). Maintenance rules govern contributors; public skill installation does not require access to private company materials.
