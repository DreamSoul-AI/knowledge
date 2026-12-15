# DreamSoul Knowledge

**English**&nbsp; | &nbsp;[**中文**](README_zh.md)

Reusable Agent Skills, standalone Tools and automation definitions. Each skill contains its own
instructions and reference material, so it can be installed independently.

## Skills

Browse general workflows by purpose. Skills tied to a specific service appear under Platform integrations. General workflows such as meeting summaries can still use Feishu as documented.

### Work and documents

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [conversation-wrap-up](skills/conversation-wrap-up/SKILL.md) | Finish authorized closeout steps, verify merges, and clean up finished branches | [English](skills/conversation-wrap-up/references/README.md) / [中文](skills/conversation-wrap-up/references/README_zh.md) |
| [work-summary](skills/work-summary/SKILL.md) | Consolidate results, evidence and unfinished work | [English](skills/work-summary/references/README.md) / [中文](skills/work-summary/references/README_zh.md) |
| [learn](skills/learn/SKILL.md) | Turn work evidence and feedback into reusable practices, retaining cases and adoption status | [Usage](skills/learn/SKILL.md) |
| [lexicon](skills/lexicon/SKILL.md) | Resolve ambiguous names and maintain scoped dictionaries of canonical terms | [Maintenance](skills/lexicon/references/maintenance.md) |
| [work-message](skills/work-message/SKILL.md) | Prepare board-specific work messages and deliver as authorized | [English](skills/work-message/references/README.md) / [中文](skills/work-message/references/README_zh.md) |
| [meeting-minutes](skills/meeting-minutes/SKILL.md) | Summarize meetings using supplied material and rules | [English](skills/meeting-minutes/references/README.md) / [中文](skills/meeting-minutes/references/README_zh.md) |

### Conversations

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [conversation-management](skills/conversation-management/SKILL.md) | Manage selected chats and route related work | [Usage](skills/conversation-management/SKILL.md) |
| [conversation-review](skills/conversation-review/SKILL.md) | Review available records, decisions and corrections | [English](skills/conversation-review/references/README.md) / [中文](skills/conversation-review/references/README_zh.md) |
| [conversation-archive](skills/conversation-archive/SKILL.md) | Preserve original records using the supported adapter | [English](skills/conversation-archive/references/README.md) / [中文](skills/conversation-archive/references/README_zh.md) / [ZIP with review](skills/conversation-archive.zip) |
| [conversation-resume](skills/conversation-resume/SKILL.md) | Continue authorized work from its actual stopping point | [English](skills/conversation-resume/references/README.md) / [中文](skills/conversation-resume/references/README_zh.md) |
| [conversation-refresh](skills/conversation-refresh/SKILL.md) | Read affected workspace rules in the selected chats | [English](skills/conversation-refresh/references/README.md) / [中文](skills/conversation-refresh/references/README_zh.md) |

Use the available records and tools for the current platform. The bundled raw-record reader and verified immutable archive currently target Codex JSONL. Codex project/sidebar changes and remote resume or refresh require the relevant native chat tools; a generic skill name does not imply those operations are supported on every platform. Supplied public Markdown or text can be reviewed within its actual coverage without claiming access to a Codex original.

conversation-archive requires the complete conversation-review package beside it. Install both paths or extract both directories from the archive ZIP. conversation-review can also be used independently.

### Recruiting

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [recruitment-posting](skills/recruitment-posting/SKILL.md) | Draft a candidate-facing job posting in the team's current format | [Usage](skills/recruitment-posting/SKILL.md) |
| [recruitment-plan](skills/recruitment-plan/SKILL.md) | Prepare channel copy, start conditions and the recruiting handoff | [Usage](skills/recruitment-plan/SKILL.md) |
| [recruitment-research](skills/recruitment-research/SKILL.md) | Research comparable jobs, compensation and channels with traceable evidence | [Usage](skills/recruitment-research/SKILL.md) |

Install any skill by its directory, then invoke it with a role name from the workspace that contains your recruiting materials. Point its project instructions or recruiting index to your current template, approved public company introduction and role documents. Cloud documents require an available connector and access. Publishing skills does not publish job postings.

### Project management

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [project-progress-sync](skills/project-progress-sync/SKILL.md) | Reconcile logs and tasks, then synchronize authorized progress changes | [English](skills/project-progress-sync/references/README.md) / [中文](skills/project-progress-sync/references/README_zh.md) |

### Research

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [brainstorm](skills/brainstorm/SKILL.md) | Find new ideas from experience and evidence, infer common patterns, expand possibilities, and focus by the goal | [English](skills/brainstorm/references/README.md) / [中文](skills/brainstorm/references/README_zh.md) |
| [general-search](skills/general-search/SKILL.md) | Research technologies, tools and engineering practices | [English](skills/general-search/references/README.md) / [中文](skills/general-search/references/README_zh.md) |
| [literature-search](skills/literature-search/SKILL.md) | Search academic literature, synthesize reviews and reusable research assets | [English](skills/literature-search/references/README.md) / [中文](skills/literature-search/references/README_zh.md) |
| [paper-intake](skills/paper-intake/SKILL.md) | Verify and file selected papers, reconcile indexes and hand off configured sync targets | [English](skills/paper-intake/references/README.md) / [中文](skills/paper-intake/references/README_zh.md) |
| [paper-analysis](skills/paper-analysis/SKILL.md) | Critical reading of selected papers | [English](skills/paper-analysis/references/README.md) / [中文](skills/paper-analysis/references/README_zh.md) |
| [product-usability-test](skills/product-usability-test/SKILL.md) | Run role-based product trials, check feature coverage and analyze usability evidence | [English](skills/product-usability-test/references/README.md) / [中文](skills/product-usability-test/references/README_zh.md) |
| [research-plan](skills/research-plan/SKILL.md) | Research ideas, study plans, and experiment protocols | [English](skills/research-plan/references/README.md) / [中文](skills/research-plan/references/README_zh.md) |

### Engineering and runtime

| **Skill** | **Purpose** | **Usage** |
| --- | --- | --- |
| [browser-test](https://github.com/DreamSoul-AI/testing-system/blob/main/skills/browser-test/SKILL.md) | Plan and run full, scoped or regression tests, with evidence, reports and a fix list | [Install / update](https://github.com/DreamSoul-AI/testing-system/blob/main/skills/browser-test/INSTALL.md) · [Usage](https://github.com/DreamSoul-AI/testing-system/blob/main/skills/browser-test/references/usage.md) · Private repository access required |
| [code-analysis](skills/code-analysis/SKILL.md) | Deliver separate architecture and source-structure reports from the same code version | [Usage and migration](skills/code-analysis/references/README.md) |
| [filescan](skills/filescan/SKILL.md) | Build or reuse source evidence tables for code analysis and changes to existing systems | [Skill](skills/filescan/SKILL.md) / [separate CLI](https://github.com/DreamSoul-AI/filescan) |
| [code-design](skills/code-design/SKILL.md) | Design target responsibilities and file layout, with tradeoffs and acceptance checks | [Usage](skills/code-design/SKILL.md) |
| [code-to-figma-workflow](skills/code-to-figma-workflow/SKILL.md) | Reconstruct editable Figma from code and deliver a feature inventory, specs and acceptance records | [English](skills/code-to-figma-workflow/references/README.md) / [中文](skills/code-to-figma-workflow/references/README_zh.md) |
| [development-plan](skills/development-plan/SKILL.md) | Plan verifiable software development stages, acceptance checks and handoffs | [English](skills/development-plan/references/README.md) / [中文](skills/development-plan/references/README_zh.md) |
| [python-environment](skills/python-environment/SKILL.md) | Inspect, prepare and troubleshoot Python environments | [English](skills/python-environment/references/README.md) / [中文](skills/python-environment/references/README_zh.md) |
| [public-website-deployment](skills/public-website-deployment/SKILL.md) | Deploy and update static sites, manage domains and migrations | [English](skills/public-website-deployment/references/README.md) / [中文](skills/public-website-deployment/references/README_zh.md) |
| [agent-experiment](skills/agent-experiment/SKILL.md) | Run bounded Agent experiments and assess observed behavior | [English](skills/agent-experiment/references/README.md) / [中文](skills/agent-experiment/references/README_zh.md) |
| [goal-setting](skills/goal-setting/SKILL.md) | Define the next verifiable objective from observed gaps | [English](skills/goal-setting/references/README.md) / [中文](skills/goal-setting/references/README_zh.md) |
| [lifelong](skills/lifelong/SKILL.md) | Continue and verify work across turns with native Goals and a fixed native sub-agent | [English](skills/lifelong/references/README.md) / [中文](skills/lifelong/references/README_zh.md) |
| [agent-patrol](skills/agent-patrol/SKILL.md) | Review authorized ongoing work and advance the next verifiable stage | [English](skills/agent-patrol/references/README.md) / [中文](skills/agent-patrol/references/README_zh.md) |
| [multi-agent](skills/multi-agent/SKILL.md) | Coordinate Agents and adapt roles as needed; Codex trial | [Usage (Chinese)](skills/multi-agent/SKILL.md) |
| [workspace-management](skills/workspace-management/SKILL.md) | Choose Workspace/Knowledge first setup or updates | [English](skills/workspace-management/references/README.md) / [中文](skills/workspace-management/references/README_zh.md) · [Workspace first setup](skills/workspace-install/SKILL.md) |
| [repository-setup](skills/repository-setup/SKILL.md) | Set up a repository from its purpose through templates, local initialization and a verified first delivery | [Usage](skills/repository-setup/SKILL.md) |

### Platform integrations

| **Platform** | **Skill** | **Purpose** | **Usage** |
| --- | --- | --- | --- |
| Feishu | [calendar-meeting-archive](skills/calendar-meeting-archive/SKILL.md) | Reuse existing results and archive calendar meetings by ownership | [English](skills/calendar-meeting-archive/references/README.md) / [中文](skills/calendar-meeting-archive/references/README_zh.md) |
| Feishu | [document-sync](skills/document-sync/SKILL.md) | Sync selected documents with baseline and conflict checks; Feishu supported | [English](skills/document-sync/references/README.md) / [中文](skills/document-sync/references/README_zh.md) |
| Feishu | [lark-auth-reuse](skills/lark-auth-reuse/SKILL.md) | Reuse existing Feishu authorization across chats and diagnose execution-identity differences | [English](skills/lark-auth-reuse/references/README.md) / [中文](skills/lark-auth-reuse/references/README_zh.md) |
| Antigravity | [antigravity-setup](skills/antigravity-setup/SKILL.md) | Prepare App/CLI, Windows entry points, authentication and MCP verification | [Installation](skills/antigravity-setup/references/windows.md) / [Verification](skills/antigravity-setup/references/verification.md) |
| Antigravity | [antigravity-cli](skills/antigravity-cli/SKILL.md) | Dispatch and resume authorized CLI tasks; verify adopted desktop bridge handoffs | [Operations and diagnostics](skills/antigravity-cli/references/session-and-diagnostics.md) |
| Google Colab | [colab](skills/colab/SKILL.md) | Run scripts in authorized Colab sessions, retrieve outputs and verify shutdown | [English](skills/colab/references/README.md) / [中文](skills/colab/references/README_zh.md) |
| Grok | [grok](skills/grok/SKILL.md) | Choose Grok Bot or the standalone Grok Build CLI; resume tasks and verify actual results | [Unified entry](skills/grok/SKILL.md) / [Bot skill](skills/grok-bot-cli/SKILL.md) / [Bot guide](skills/grok-bot-cli/references/connection.md) |
| GitHub | [github-summary](skills/github-summary/SKILL.md) | Receive versioned Learnings and consolidate them by recipient | [English](skills/github-summary/references/README.md) / [中文](skills/github-summary/references/README_zh.md) |
| Windows | [cpu-memory-cleanup](https://github.com/DreamSoul-AI/cpu-memory-cleanup) | Complete Skill, runtime and packages maintained by the product | [Install](https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/main/docs/agent-skill/README.md) / [中文](https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/main/docs/agent-skill/README_zh.md) / [Release](https://github.com/DreamSoul-AI/cpu-memory-cleanup/releases/tag/v0.5.2) |


### Design

| **Platform** | **Skill** | **Purpose** | **Installation** |
| --- | --- | --- | --- |
| Figma | [figma-design](https://github.com/DreamSoul-AI/figma/blob/main/src/figma-design/SKILL.md) | Create editable designs, define interaction strategies and verify actual prototype outcomes | [v1.1.2 release and installation](https://github.com/DreamSoul-AI/figma/releases/tag/figma-design-v1.1.2) · Figma repository access required |

The complete workflow and translation manuals are maintained in the Figma repository; knowledge provides discovery and installation links without a second maintained copy.

For Figma Design, download the ZIP from the Figma release page. Extract the entire `figma-design` folder into `<project>/.agents/skills/`, then invoke `$figma-design` in Codex. The ZIP includes the instructions, Node.js tools, and bundled dependencies. Use the install steps on the release page for runtime requirements. If upgrading an installation named `figma-design-delivery`, preserve personal changes before replacing it with the complete new package, and avoid loading both names.

## Tools

| **Platform** | **Tool** | **Purpose** | **Usage** |
| --- | --- | --- | --- |
| Grok Bot | [grok-bot-cli](tools/grok-bot-cli/) | Launch the locally installed upstream CLI | [English](tools/grok-bot-cli/README.md) / [中文](tools/grok-bot-cli/README_zh.md) |
| Codex / VS Code / Windows | [codex-vscode-windows-notify](tools/codex-vscode-windows-notify/) | Native Windows notifications for Codex turns in VS Code | [English](tools/codex-vscode-windows-notify/README.md) / [中文](tools/codex-vscode-windows-notify/README_zh.md) |
| Local filesystem | [shared-repository-resources](tools/shared-repository-resources/) | Reuse configurable directory resources; new examples use `shared/` storage and `.shared/` entries | [English](tools/shared-repository-resources/README.md) / [中文](tools/shared-repository-resources/README_zh.md) |
| Xiaomi Notes | [小米Note](tools/xiaomi-note/) | Manage monthly checklists and quick notes with Xiaomi Cloud sync | [English](tools/xiaomi-note/README.md) / [中文](tools/xiaomi-note/README_zh.md) |

## Automations

Automations are maintained separately in [automations](automations/README.md), composing skills through task prompts and external configuration.

Use [automation-install](skills/automation-install/SKILL.md) for first-time batch setup. In Codex, review existing tasks and timing, then default to a local Heartbeat continuing the specified chat. Use the corresponding independent mode only when explicitly requested for project work or a new task per run; see [Codex deployment](automations/README.md#codex-deployment).

| Automation | Purpose | Status | Usage |
| --- | --- | --- | --- |
| [scheduled-meeting-summary](automations/scheduled-meeting-summary/) | Incremental meeting archiving, summaries and authorized delivery | First version; manual reuse path verified | [English](automations/scheduled-meeting-summary/README.md) / [中文](automations/scheduled-meeting-summary/README_zh.md) |
| [scheduled-email-summary](automations/scheduled-email-summary/) | Summarize user-configured mailboxes with topics, next actions and original links | First definition; Outlook read and format verified, scheduling pending | [English](automations/scheduled-email-summary/README.md) / [中文](automations/scheduled-email-summary/README_zh.md) |
| [scheduled-workspace-sync](automations/scheduled-workspace-sync/) | Update adopted workspaces, skills and tools | Full check validated; updates and triggering pending | [English](automations/scheduled-workspace-sync/README.md) / [中文](automations/scheduled-workspace-sync/README_zh.md) |
| [scheduled-github-summary](automations/scheduled-github-summary/) | Inspect repositories, PR/CI and Issues; hand off experience candidates | Shared definition; bounded preview verified, triggering unverified | [English](automations/scheduled-github-summary/README.md) / [中文](automations/scheduled-github-summary/README_zh.md) |
| [scheduled-learning](automations/scheduled-learning/) | Incremental learning intake, topic consolidation and dictionary handoff | Shared definition; isolated checks, scheduler not tested | [English](automations/scheduled-learning/README.md) / [中文](automations/scheduled-learning/README_zh.md) |
| [scheduled-lexicon](automations/scheduled-lexicon/) | Maintain scoped dictionaries | First version | [English](automations/scheduled-lexicon/README.md) / [中文](automations/scheduled-lexicon/README_zh.md) |
| [scheduled-work-summary](automations/scheduled-work-summary/) | Summarize work over a daily or weekly window | First version | [English](automations/scheduled-work-summary/README.md) / [中文](automations/scheduled-work-summary/README_zh.md) |
| [scheduled-meeting-background](automations/scheduled-meeting-background/) | Prepare the background for a configured meeting series | First version | [English](automations/scheduled-meeting-background/README.md) / [中文](automations/scheduled-meeting-background/README_zh.md) |

Deployment uses the actual project's configuration and confirmed scheduler scope. New generation, upload writes and scheduled triggering were not exercised in the latest manual run; see the [automation registry](automations/README.md) for validation details.

## Install in Codex

For Workspace or Knowledge setup/update, start with [workspace-management](skills/workspace-management/references/README.md). First Workspace preparation uses workspace-install; the existing direct entry skills remain available. Before the router is installed, send:

```text
Use the existing skill-installer to install https://github.com/DreamSoul-AI/knowledge/tree/main/skills/workspace-management, then choose the setup/update route for my Workspace and Knowledge targets and fetch only missing dependencies. Continue public first installation if private Workspace access is unavailable.
```

Send this message to Codex to install one skill:

```text
$skill-installer
Install the skill at:
https://github.com/DreamSoul-AI/knowledge/tree/main/skills/paper-analysis
```

Replace paper-analysis with the directory name of a skill hosted in this repository.
To install manually for a project, copy the entire skill directory into
`<project>/.agents/skills/`. Keep SKILL.md and all bundled directories, including scripts/, together.

After installation, ask Codex to use the skill, for example:
“Use paper-analysis to analyze this paper.”

The former `ai-work-message` skill is now `work-message`. Install the complete
[work-message directory](skills/work-message/). Preserve personal changes before
replacing an old installation, and keep only the new skill active. Old document
URLs remain migration notices; they are not a second installable package.

Conversation skills now use `conversation-management`, `conversation-review`, `conversation-archive`, `conversation-resume` and `conversation-refresh`. Previous names `codex-conversation-management`, `codex-conversation-review`, `codex-conversation-archive`, `resume-chat` (earlier `resume-interrupted-chat`) and `refresh-chat` are migration references only. Preserve personal changes when replacing complete packages and keep only the current names discoverable; do not install old names as additional active skills.

## Structure

- `skills/<name>/SKILL.md`: when to use the skill and how to perform the task.
- `skills/<name>/agents/openai.yaml`: Codex interface metadata.
- `skills/<name>/references/`: English and Chinese guides, read when relevant.
- `tools/<name>/`: standalone tools with their own scripts and guides.
- `automations/<name>/`: task prompts, example configuration and bilingual guides.

Each guide is maintained inside its skill. Links to other skills on GitHub are
optional further reading, not required local dependencies.

## License

[MIT](LICENSE)


## Repository maintenance

See [repository conventions](REPO.md) and the [engineering document index](docs/README.md) for maintenance.

Repository: [DreamSoul-AI/knowledge](https://github.com/DreamSoul-AI/knowledge). Read [AGENTS.md](AGENTS.md) for repository maintenance and shared-reference discovery. These rules govern maintainers; installing a skill does not require access to DreamSoul private documents.

This repository distributes Markdown instructions, YAML metadata and bundled scripts. Runtime requirements and checks belong to each skill or tool guide; there is no single repository-wide build or test command. Keep guides, scripts, references and licenses together.

Repository-wide execution evidence is available in [Run Record](<docs/运行记录 Run Record/>), and change descriptions in [Development Record](<docs/开发记录 Development Record/>). General Search, architecture, code structure, development plan and active defects do not yet have separate repository-wide entries. Track these gaps without treating per-skill user guides as completed project engineering documents. No standalone literature review or research plan is currently maintained for this distribution repository. Keep both root READMEs consistent when entries, requirements or scope change.

Candidate-specific work is tracked in the [shared-resource integration plan](<docs/开发 Development/开发计划 Development Plan 多仓库共享资源接入.md>). This does not complete repository-wide engineering documentation.

Document roles follow AGENTS.md: General Search covers mechanisms, options, sources and current conclusions. Design decisions, migrations and fixes belong in Development Record; executions and past results belong in Run Record, without history-summary chapters in research documents. Designs describe the chosen direction and implementation gaps; plans describe future work and acceptance criteria. Review and migrate existing content file by file where needed; renaming alone does not complete this work.

Common development uses `dev` for integration and `main` for published versions. Registered personal long-lived branches follow [repository conventions](REPO.md) and are excluded from task-branch cleanup. Start necessary short-lived branches from `dev`, merge through a reviewed and validated PR, then release with a `dev → main` PR. Delete completed remote and unused local short-lived branches during the same closeout; preserve uncommitted work and check attached worktrees before cleanup.

### Capability candidates

**Shared resources across repositories**: the [tool](tools/shared-repository-resources/README.md) now accepts arbitrary directory resource names and per-repository mappings. A research profile is an optional example. Agent-level discovery and migration orchestration remain candidates; no separate skill has been added. See the [current plan](<docs/开发 Development/开发计划 Development Plan 多仓库共享资源接入.md>) for remaining work and adoption boundaries.
