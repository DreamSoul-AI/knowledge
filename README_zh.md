# DreamSoul Knowledge

[**English**](README.md) | **中文**

可复用的 Agent 技能、独立工具和定时任务定义。按用途选择能力，每个技能独立维护执行说明与实际依赖。

## 开始使用

- 首次准备或更新环境，从[工作区管理 workspace-management](skills/workspace-management/SKILL.md)选择路径；只安装 Knowledge、只准备 Workspace 或只更新已采用能力，也有下面的直接入口。
- 只用一个技能，向 Codex 发送下方示例，将 `paper-analysis` 换成目录中的技能名。

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/paper-analysis 的完整技能包。
```

管理入口尚未安装、手动安装、外部 Figma 安装及旧名升级，见[安装与使用](docs/安装与使用.md)。安装完整目录并保留个人修改；账号、工具和调度按各自说明准备。

## 技能 Skills

[环境与安装](#环境与安装) · [工作与协作](#工作与协作) · [对话](#对话) · [调研研究](#调研研究) · [研发运行](#研发运行) · [平台接入](#平台接入) · [设计](#设计)

### 环境与安装

| **技能** | **用途** | **说明** |
| --- | --- | --- |
| [工作区管理 workspace-management](skills/workspace-management/SKILL.md) | 选择工作区和 Knowledge 的安装或更新路径 | [用法](skills/workspace-management/SKILL.md) |
| [工作区安装 workspace-install](skills/workspace-install/SKILL.md) | 首次准备 Workspace，复用现有统一安装流程 | [用法](skills/workspace-install/SKILL.md) |
| [Knowledge 安装 knowledge-install](skills/knowledge-install/SKILL.md) | 首装公开能力，按权限接续 Workspace 准备 | [用法](skills/knowledge-install/SKILL.md) |
| [能力更新 knowledge-update](skills/knowledge-update/SKILL.md) | 更新已采用的技能与工具，保留本地定制 | [用法](skills/knowledge-update/SKILL.md) |
| [工作区同步 workspace-sync](skills/workspace-sync/SKILL.md) | 合并工作区规则，接续能力更新及已配置的资料同步 | [用法](skills/workspace-sync/SKILL.md) |
| [自动化安装 automation-install](skills/automation-install/SKILL.md) | 核对并接入已有定时定义，按采用者配置部署 | [用法](skills/automation-install/SKILL.md) |

### 工作与协作

| **技能** | **用途** | **说明** |
| --- | --- | --- |
| [收尾 wrap-up](skills/wrap-up/SKILL.md) | 默认先盘点能否收尾，明确要求后执行尾项 | [English](skills/wrap-up/references/README.md) / [中文](skills/wrap-up/references/README_zh.md) |
| [工作总结 work-summary](skills/work-summary/SKILL.md) | 盘点成果、依据和未收尾项 | [English](skills/work-summary/references/README.md) / [中文](skills/work-summary/references/README_zh.md) |
| [学习与经验提炼 learn](skills/learn/SKILL.md) | 回看过程、积累案例并提炼有依据的可复用做法 | [使用说明](skills/learn/SKILL.md) |
| [词库 lexicon](skills/lexicon/SKILL.md) | 查用模糊词和常用写法，按项目、仓库及个人维护词库 | [维护说明](skills/lexicon/references/maintenance.md) |
| [工作留言 work-message](skills/work-message/SKILL.md) | 按各留言板成文，按授权交付 | [English](skills/work-message/references/README.md) / [中文](skills/work-message/references/README_zh.md) |
| [会议总结 meeting-minutes](skills/meeting-minutes/SKILL.md) | 结合原始材料、补充材料和规范整理会议 | [English](skills/meeting-minutes/references/README.md) / [中文](skills/meeting-minutes/references/README_zh.md) |
| [项目进展同步 project-progress-sync](skills/project-progress-sync/SKILL.md) | 核对日志和任务差异，按授权双向同步进展 | [English](skills/project-progress-sync/references/README.md) / [中文](skills/project-progress-sync/references/README_zh.md) |
| [招聘启事 recruitment-posting](skills/recruitment-posting/SKILL.md) | 沿用团队现用版式，拟定候选人可读的岗位启事 | [用法](skills/recruitment-posting/SKILL.md) |
| [招聘计划 recruitment-plan](skills/recruitment-plan/SKILL.md) | 准备渠道文案、启动条件和招聘交接 | [用法](skills/recruitment-plan/SKILL.md) |
| [招聘调研 recruitment-research](skills/recruitment-research/SKILL.md) | 查证可比岗位、公开薪酬和招聘渠道，保留来源 | [用法](skills/recruitment-research/SKILL.md) |

### 对话

| **技能** | **用途** | **说明** |
| --- | --- | --- |
| [对话管理 conversation-management](skills/conversation-management/SKILL.md) | 管理指定对话，衔接相关能力 | [用法](skills/conversation-management/SKILL.md) |
| [对话回顾 conversation-review](skills/conversation-review/SKILL.md) | 回看已有记录、决定和纠正 | [English](skills/conversation-review/references/README.md) / [中文](skills/conversation-review/references/README_zh.md) |
| [对话归档 conversation-archive](skills/conversation-archive/SKILL.md) | 按受支持的适配保真保存原文 | [English](skills/conversation-archive/references/README.md) / [中文](skills/conversation-archive/references/README_zh.md) / [含 review 的 ZIP](skills/conversation-archive.zip) |
| [对话恢复 conversation-resume](skills/conversation-resume/SKILL.md) | 沿实际断点继续已授权工作 | [English](skills/conversation-resume/references/README.md) / [中文](skills/conversation-resume/references/README_zh.md) |
| [对话刷新 conversation-refresh](skills/conversation-refresh/SKILL.md) | 按变化让指定对话重读工作区规则 | [English](skills/conversation-refresh/references/README.md) / [中文](skills/conversation-refresh/references/README_zh.md) |

### 调研研究

| **技能** | **用途** | **说明** |
| --- | --- | --- |
| [头脑风暴 brainstorm](skills/brainstorm/SKILL.md) | 比较研究或设计方向，将所选方向收成适度设计 | [用法](skills/brainstorm/SKILL.md) |
| [通用调研 general-search](skills/general-search/SKILL.md) | 调研技术、工具和工程实践 | [English](skills/general-search/references/README.md) / [中文](skills/general-search/references/README_zh.md) |
| [文献调研 literature-search](skills/literature-search/SKILL.md) | 检索筛选文献，形成综述与跨论文可复用研究资产 | [English](skills/literature-search/references/README.md) / [中文](skills/literature-search/references/README_zh.md) |
| [论文入库 paper-intake](skills/paper-intake/SKILL.md) | 核验并收录指定论文，维护索引及多目标同步交接 | [English](skills/paper-intake/references/README.md) / [中文](skills/paper-intake/references/README_zh.md) |
| [论文分析 paper-analysis](skills/paper-analysis/SKILL.md) | 论文精读与分析 | [English](skills/paper-analysis/references/README.md) / [中文](skills/paper-analysis/references/README_zh.md) |
| [研究计划 research-plan](skills/research-plan/SKILL.md) | 从灵感形成研究计划与实验方案 | [English](skills/research-plan/references/README.md) / [中文](skills/research-plan/references/README_zh.md) |

### 研发运行

| **技能** | **用途** | **说明** |
| --- | --- | --- |
| [代码分析 code-analysis](skills/code-analysis/SKILL.md) | 同版源码分别交付架构与代码结构分析 | [用法与旧调用接续](skills/code-analysis/references/README_zh.md) |
| [FileScan 源码扫描 filescan](skills/filescan/SKILL.md) | 用节点表、关系表和源码位置支撑代码分析与存量改造 | [技能用法](skills/filescan/SKILL.md) / [独立 CLI](https://github.com/DreamSoul-AI/filescan) |
| [代码设计 code-design](skills/code-design/SKILL.md) | 设计目标职责与文件布局，说明取舍和验收 | [用法](skills/code-design/SKILL.md) |
| [代码复刻 Figma code-to-figma-workflow](skills/code-to-figma-workflow/SKILL.md) | 从代码复刻可编辑的 Figma，交付功能目录、设计规范和验收记录 | [English](skills/code-to-figma-workflow/references/README.md) / [中文](skills/code-to-figma-workflow/references/README_zh.md) |
| [Python 环境管理与排障 python-environment](skills/python-environment/SKILL.md) | 检查、准备与诊断项目环境，优先复用已有环境 | [English](skills/python-environment/references/README.md) / [中文](skills/python-environment/references/README_zh.md) |
| [公开网站部署 public-website-deployment](skills/public-website-deployment/SKILL.md) | 发布和更新静态网站，管理域名及迁移 | [English](skills/public-website-deployment/references/README.md) / [中文](skills/public-website-deployment/references/README_zh.md) |
| [Agent 实验执行 agent-experiment](skills/agent-experiment/SKILL.md) | 实跑有界 Agent 实验，核对实际行为和结论 | [English](skills/agent-experiment/references/README.md) / [中文](skills/agent-experiment/references/README_zh.md) |
| [多 Agent 协作 multi-agent](skills/multi-agent/SKILL.md) | 组织分工、验收与接续，条件变化时按需调整角色；Codex 试用版 | [使用说明](skills/multi-agent/SKILL.md) |
| [新建仓库 repository-setup](skills/repository-setup/SKILL.md) | 按用途选模板，完成本地初始化与首次可验证交付 | [用法](skills/repository-setup/SKILL.md) |

### 平台接入

| **平台** | **技能** | **用途** | **说明** |
| --- | --- | --- | --- |
| 飞书 | [日历会议归档 calendar-meeting-archive](skills/calendar-meeting-archive/SKILL.md) | 按负责人归档会议，优先复用已有成果 | [English](skills/calendar-meeting-archive/references/README.md) / [中文](skills/calendar-meeting-archive/references/README_zh.md) |
| 飞书 | [文档同步 document-sync](skills/document-sync/SKILL.md) | 同步指定文档，检查基线和冲突，目前支持飞书 | [English](skills/document-sync/references/README.md) / [中文](skills/document-sync/references/README_zh.md) |
| 飞书 | [飞书授权复用 lark-auth-reuse](skills/lark-auth-reuse/SKILL.md) | 复用对话间已有飞书授权，诊断执行身份差异 | [English](skills/lark-auth-reuse/references/README.md) / [中文](skills/lark-auth-reuse/references/README_zh.md) |
| Antigravity | [Antigravity 安装 antigravity-setup](skills/antigravity-setup/SKILL.md) | 准备 App/CLI、Windows 入口、认证及 MCP 验收 | [安装说明](skills/antigravity-setup/references/windows.md) / [验收说明](skills/antigravity-setup/references/verification.md) |
| Antigravity | [Antigravity CLI](skills/antigravity-cli/SKILL.md) | 派发与接续已授权 CLI 任务，核对已接入桌面桥接的交办回执 | [操作与诊断](skills/antigravity-cli/references/session-and-diagnostics.md) |
| Grok | [Grok](skills/grok/SKILL.md) | 选择 Grok Bot 或独立 Grok Build，接续原会话并核验实际产物 | [统一入口](skills/grok/SKILL.md) / [Bot 技能](skills/grok-bot-cli/SKILL.md) / [Bot 说明](skills/grok-bot-cli/references/connection.md) |
| GitHub | [GitHub 汇总 github-summary](skills/github-summary/SKILL.md) | 接收固定版本经验原文，按接收方归并 | [English](skills/github-summary/references/README.md) / [中文](skills/github-summary/references/README_zh.md) |
| Windows | [CPU 内存清理 cpu-memory-cleanup](skills/cpu-memory-cleanup/SKILL.md) | 读取 Windows 内存，按请求整理工作集 | [English](skills/cpu-memory-cleanup/references/README.md) / [中文](skills/cpu-memory-cleanup/references/README_zh.md) / [安装包](skills/cpu-memory-cleanup.zip) |

### 设计

| **平台** | **技能** | **用途** | **安装** |
| --- | --- | --- | --- |
| Figma | [Figma 设计 figma-design](https://github.com/DreamSoul-AI/figma/blob/main/src/figma-design/SKILL.md) | 制作可编辑设计稿，写清交互策略并按实际结果验收原型 | [v1.1.2 安装包与说明](https://github.com/DreamSoul-AI/figma/releases/tag/figma-design-v1.1.2)，需要 Figma 仓库访问权限 |

## 工具 Tools

| **平台** | **工具** | **用途** | **使用说明** |
| --- | --- | --- | --- |
| Grok Bot | [Grok Bot 命令行工具 grok-bot-cli](tools/grok-bot-cli/) | 启动本机安装的上游 CLI | [English](tools/grok-bot-cli/README.md) / [中文](tools/grok-bot-cli/README_zh.md) |
| Codex / VS Code / Windows | [Codex VS Code 通知 codex-vscode-windows-notify](tools/codex-vscode-windows-notify/) | Codex VS Code 任务完成后的原生 Windows 通知 | [English](tools/codex-vscode-windows-notify/README.md) / [中文](tools/codex-vscode-windows-notify/README_zh.md) |
| Windows | [CPU 内存清理 cpu-memory-cleanup](tools/cpu-memory-cleanup/) | 内存Package与CLI接入说明，不复制清理实现 | [English](tools/cpu-memory-cleanup/README.md) / [中文](tools/cpu-memory-cleanup/README_zh.md) |
| 本地文件系统 | [多仓库共享资源接入 shared-repository-resources](tools/shared-repository-resources/) | 按配置复用目录资源；新示例使用 `shared/` 存储、`.shared/` 仓内入口 | [English](tools/shared-repository-resources/README.md) / [中文](tools/shared-repository-resources/README_zh.md) |

## 定时任务 Automations

[任务总表](automations/README_zh.md)集中维护现有定义、配置与验证范围；首次接入用[自动化安装 automation-install](skills/automation-install/SKILL.md)。Codex 默认用本机 Heartbeat 接续指定对话，其他模式按明确选择；仓库定义不代表已在使用者环境启用。

## 维护与许可证

[仓库约定](REPO.md) · [文档与历史证据](docs/README.md) · [MIT 许可证](LICENSE)。维护规则约束仓库维护者，不将公司私有资料变成安装公共技能的前置条件。
