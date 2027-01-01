# DreamSoul Knowledge

[**English**](README.md) | **中文**

开放、可复用的 **Agent 技能**（Skills）、**独立工具**（Tools）与**定时任务**（Automations）。所有技能均采用标准 `SKILL.md` + `references/` 结构，通用于 Codex、Antigravity、Cursor、Claude Code 等支持 Agent Skills 的智能体。

## 一、快速开始

- **用任意 Agent 安装单个技能**：把下面这段话发给你的 Agent，把 `paper-analysis` 换成目标技能目录名即可。

```text
请帮我把 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/paper-analysis 的完整技能包安装到本地技能目录，保留 SKILL.md 和全部引用文件。
```

- **快捷方式**：在 Codex 中可在开头加 `$skill-installer`；手动安装可直接克隆本仓库，将下方链接指向的完整叶包目录复制到对应 Agent 的技能目录。
- **整套环境初始化或批量更新**：从 [工作区管理 workspace-management](skills/workspace/workspace-management/SKILL.md) 选择路径，或直接使用下方 [（一）Workspace](#workspace) 与 [（二）Knowledge](#knowledge) 入口。

管理入口初始化、手动安装、外部 Figma 安装及旧名迁移，见 [安装与使用](docs/安装与使用.md)。安装完整目录并保留个人修改；外部工具、账号和调度按各自说明准备。

分类、实际目录和安装路径见 [技能目录](skills/README.md)。分类目录不单独安装；平铺旧目录是兼容副本。

## 二、技能目录

<a id="workspace"></a>

### （一）Workspace

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [工作区安装 workspace-install](skills/workspace/workspace-install/SKILL.md) | 首次准备 Workspace，复用现有统一安装流程 | [English](skills/workspace/workspace-install/references/README.md) / [中文](skills/workspace/workspace-install/references/README_zh.md) |
| [工作区维护 workspace-maintenance](skills/workspace/workspace-maintenance/SKILL.md) | 统筹工作区关系、模板采用及已采用能力更新 | [English](skills/workspace/workspace-maintenance/references/README.md) / [中文](skills/workspace/workspace-maintenance/references/README_zh.md) |
| [工作区管理 workspace-management](skills/workspace/workspace-management/SKILL.md) | 选择工作区和 Knowledge 的安装或更新路径 | [English](skills/workspace/workspace-management/references/README.md) / [中文](skills/workspace/workspace-management/references/README_zh.md) |
| [工作区同步 workspace-sync](skills/workspace/workspace-sync/SKILL.md) | 按配置核对和同步工作区目录及资料 | [English](skills/workspace/workspace-sync/references/README.md) / [中文](skills/workspace/workspace-sync/references/README_zh.md) |

<a id="knowledge"></a>

### （二）Knowledge

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [Knowledge 安装 knowledge-install](skills/knowledge/knowledge-install/SKILL.md) | 首装公开能力，按权限接续 Workspace 准备 | [English](skills/knowledge/knowledge-install/references/README.md) / [中文](skills/knowledge/knowledge-install/references/README_zh.md) |
| [能力更新 knowledge-update](skills/knowledge/knowledge-update/SKILL.md) | 更新已采用的技能与工具，保留本地定制 | [English](skills/knowledge/knowledge-update/references/README.md) / [中文](skills/knowledge/knowledge-update/references/README_zh.md) |

### （三）Automation

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [自动化安装 automation-install](skills/automation/automation-install/SKILL.md) | 核对并接入已有定时定义，按采用者配置部署 | [English](skills/automation/automation-install/references/README.md) / [中文](skills/automation/automation-install/references/README_zh.md) |

### （四）Conversation

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [对话归档 conversation-archive](skills/conversation/conversation-archive/SKILL.md) | 按受支持的适配保真保存原文 | [English](skills/conversation/conversation-archive/references/README.md) / [中文](skills/conversation/conversation-archive/references/README_zh.md) |
| [对话维护 conversation-maintenance](skills/conversation/conversation-maintenance/SKILL.md) | 检查对话环境与关联，按批准范围处理并回读 | [English](skills/conversation/conversation-maintenance/references/README.md) / [中文](skills/conversation/conversation-maintenance/references/README_zh.md) |
| [对话管理 conversation-management](skills/conversation/conversation-management/SKILL.md) | 管理指定对话，衔接相关能力 | [English](skills/conversation/conversation-management/references/README.md) / [中文](skills/conversation/conversation-management/references/README_zh.md) |
| [对话刷新 conversation-refresh](skills/conversation/conversation-refresh/SKILL.md) | 按变化让指定对话重读工作区规则 | [English](skills/conversation/conversation-refresh/references/README.md) / [中文](skills/conversation/conversation-refresh/references/README_zh.md) |
| [对话恢复 conversation-resume](skills/conversation/conversation-resume/SKILL.md) | 沿实际断点继续已授权工作 | [English](skills/conversation/conversation-resume/references/README.md) / [中文](skills/conversation/conversation-resume/references/README_zh.md) |
| [对话回顾 conversation-review](skills/conversation/conversation-review/SKILL.md) | 回看已有记录、决定和纠正 | [English](skills/conversation/conversation-review/references/README.md) / [中文](skills/conversation/conversation-review/references/README_zh.md) |
| [对话收尾 conversation-wrap-up](skills/conversation/conversation-wrap-up/SKILL.md) | 执行已获准的对话收尾，核实合并并清理已完成的短期分支 | [English](skills/conversation/conversation-wrap-up/references/README.md) / [中文](skills/conversation/conversation-wrap-up/references/README_zh.md) |

### （五）Agent

#### 1. 规划

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [对齐 alignment](skills/agent/planning/alignment/SKILL.md) | 校准人的目标与Agent理解，形成共识并用实际结果核验 | [English](skills/agent/planning/alignment/references/README.md) / [中文](skills/agent/planning/alignment/references/README_zh.md) |
| [头脑风暴 brainstorm](skills/agent/planning/brainstorm/SKILL.md) | 从经历、知识和上下文找灵感，汇集共同关系、发散、推演，再按目标聚焦 | [English](skills/agent/planning/brainstorm/references/README.md) / [中文](skills/agent/planning/brainstorm/references/README_zh.md) |
| [目标制定 goal-setting](skills/agent/planning/goal-setting/SKILL.md) | 用实测差距制定下一项可验收的目标 | [English](skills/agent/planning/goal-setting/references/README.md) / [中文](skills/agent/planning/goal-setting/references/README_zh.md) |

#### 2. 执行

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [永生模式 lifelong](skills/agent/execution/lifelong/SKILL.md) | 让同一主对话用 Goals 和固定原生子代理持续接续并验收 | [English](skills/agent/execution/lifelong/references/README.md) / [中文](skills/agent/execution/lifelong/references/README_zh.md) |
| [speedup](skills/agent/execution/speedup/SKILL.md) | 按需选择最短可信交付路径，复用有效证据并减少重复 | [English](skills/agent/execution/speedup/references/README.md) / [中文](skills/agent/execution/speedup/references/README_zh.md) |

#### 3. 实验

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [Agent 实验执行 agent-experiment](skills/agent/experiment/agent-experiment/SKILL.md) | 实跑有界 Agent 实验，核对实际行为和结论 | [English](skills/agent/experiment/agent-experiment/references/README.md) / [中文](skills/agent/experiment/agent-experiment/references/README_zh.md) |

#### 4. 协作

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [Agent Hub 操作 agent-hub](skills/agent/coordination/agent-hub/SKILL.md) | 使用现有 Agent Hub 领取和回报已授权工作 | [English](skills/agent/coordination/agent-hub/references/README.md) / [中文](skills/agent/coordination/agent-hub/references/README_zh.md) |
| [Agent 巡检 agent-patrol](skills/agent/coordination/agent-patrol/SKILL.md) | 核对已授权任务的实际状态，推进可完整验收的下一阶段 | [English](skills/agent/coordination/agent-patrol/references/README.md) / [中文](skills/agent/coordination/agent-patrol/references/README_zh.md) |
| [多 Agent 协作 multi-agent](skills/agent/coordination/multi-agent/SKILL.md) | 组织分工、验收与接续，条件变化时按需调整角色 | [English](skills/agent/coordination/multi-agent/references/README.md) / [中文](skills/agent/coordination/multi-agent/references/README_zh.md) |

#### 5. 学习

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [学习与经验提炼 learn](skills/agent/rsi/learn/SKILL.md) | 回看过程、积累案例并提炼有依据的可复用做法 | [English](skills/agent/rsi/learn/references/README.md) / [中文](skills/agent/rsi/learn/references/README_zh.md) |
| [词库 lexicon](skills/agent/rsi/lexicon/SKILL.md) | 查用模糊词和常用写法，按项目、仓库及个人维护词库 | [English](skills/agent/rsi/lexicon/references/README.md) / [中文](skills/agent/rsi/lexicon/references/README_zh.md) |

### （六）Work

按[记录](skills/work/records/README.md)、[任务](skills/work/tasks/README.md)、[资料](skills/work/information/README.md)与[沟通](skills/work/communication/README.md)组织完整技能。

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [文档同步 document-sync](skills/work/information/document-sync/SKILL.md) | 同步指定文档，检查基线和冲突，目前支持飞书 | [English](skills/work/information/document-sync/references/README.md) / [中文](skills/work/information/document-sync/references/README_zh.md) |
| [通用调研 general-search](skills/work/information/general-search/SKILL.md) | 调研技术、工具和工程实践 | [English](skills/work/information/general-search/references/README.md) / [中文](skills/work/information/general-search/references/README_zh.md) |
| [个人日志 personal-log](skills/work/records/personal-log/SKILL.md) | 按用户配置和授权原位维护日志，保留手改并核对接续 | [English](skills/work/records/personal-log/references/README.md) / [中文](skills/work/records/personal-log/references/README_zh.md) |
| [项目进展同步 project-progress-sync](skills/work/tasks/project-progress-sync/SKILL.md) | 核对日志和任务差异，按授权双向同步进展 | [English](skills/work/tasks/project-progress-sync/references/README.md) / [中文](skills/work/tasks/project-progress-sync/references/README_zh.md) |
| [待办收集 todo-collection](skills/work/tasks/todo-collection/SKILL.md) | 核对授权来源，生成可追溯、去重的待办候选 | [English](skills/work/tasks/todo-collection/references/README.md) / [中文](skills/work/tasks/todo-collection/references/README_zh.md) |
| [工作留言 work-message](skills/work/communication/work-message/SKILL.md) | 按各留言板成文，按授权交付 | [English](skills/work/communication/work-message/references/README.md) / [中文](skills/work/communication/work-message/references/README_zh.md) |
| [工作总结 work-summary](skills/work/records/work-summary/SKILL.md) | 盘点成果、依据和未收尾项 | [English](skills/work/records/work-summary/references/README.md) / [中文](skills/work/records/work-summary/references/README_zh.md) |
| [整体收工 work-wrap-up](skills/work/tasks/work-wrap-up/SKILL.md) | 完成已授权收尾并保留受阻接续 | [English](skills/work/tasks/work-wrap-up/references/README.md) / [中文](skills/work/tasks/work-wrap-up/references/README_zh.md) |

### （七）Meeting

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [会议归档 meeting-archive](skills/meeting/meeting-archive/SKILL.md) | 按负责人归档会议，优先复用已有成果 | [English](skills/meeting/meeting-archive/references/README.md) / [中文](skills/meeting/meeting-archive/references/README_zh.md) |
| [会议背景 meeting-background](skills/meeting/meeting-background/SKILL.md) | 按使用者配置的来源与版式准备本人会议背景 | [English](skills/meeting/meeting-background/references/README.md) / [中文](skills/meeting/meeting-background/references/README_zh.md) |
| [会议总结 meeting-minutes](skills/meeting/meeting-minutes/SKILL.md) | 结合原始材料、补充材料和规范整理会议 | [English](skills/meeting/meeting-minutes/references/README.md) / [中文](skills/meeting/meeting-minutes/references/README_zh.md) |

### （八）Google

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [Antigravity 调用 antigravity-cli](skills/google/antigravity/antigravity-cli/SKILL.md) | 派发与接续已授权 CLI 任务，核对已接入桌面桥接的交办回执 | [English](skills/google/antigravity/antigravity-cli/references/README.md) / [中文](skills/google/antigravity/antigravity-cli/references/README_zh.md) |
| [Antigravity 安装 antigravity-setup](skills/google/antigravity/antigravity-setup/SKILL.md) | 准备 App/CLI、Windows 入口、认证及 MCP 验收 | [English](skills/google/antigravity/antigravity-setup/references/README.md) / [中文](skills/google/antigravity/antigravity-setup/references/README_zh.md) |
| [Colab 运行时调用 colab](skills/google/colab/SKILL.md) | 在授权的 Colab 会话中执行脚本、取回产物并核对释放状态 | [English](skills/google/colab/references/README.md) / [中文](skills/google/colab/references/README_zh.md) |

### （九）Lark

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [飞书授权复用 lark-auth-reuse](skills/lark/lark-auth-reuse/SKILL.md) | 复用对话间已有飞书授权，诊断执行身份差异 | [English](skills/lark/lark-auth-reuse/references/README.md) / [中文](skills/lark/lark-auth-reuse/references/README_zh.md) |
| [飞书信息收集 lark-collection](skills/lark/lark-collection/SKILL.md) | 汇集配置的飞书信息、变化和未处理项，保存本地已读与逐源断点，将明确行动交待办收集 | [English](skills/lark/lark-collection/references/README.md) / [中文](skills/lark/lark-collection/references/README_zh.md) |
| [飞书评论审阅与回复 lark-comment-review](skills/lark/lark-comment-review/SKILL.md) | 读完整评论串、对照正文拟回复，按明确授权原位回写并核验状态 | [English](skills/lark/lark-comment-review/references/README.md) / [中文](skills/lark/lark-comment-review/references/README_zh.md) |

### （十）Grok

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [Grok Bot 接入 grok-bot](skills/grok-bot/SKILL.md) | 通过本机 Grok Bot CLI 或 MCP 查询 Bot、检查会话及收发消息 | [English](skills/grok-bot/references/README.md) / [中文](skills/grok-bot/references/README_zh.md) |
| [Grok Build 接入 grok-build](skills/grok-build/SKILL.md) | 通过独立 Grok Build CLI（含合并的 cursor-agent 兼容入口）派活、接续、升降级并验收 | [English](skills/grok-build/references/README.md) / [中文](skills/grok-build/references/README_zh.md) |

### （十一）系统

| 平台 | 技能 | 用途 | 说明 |
| --- | --- | --- | --- |
| Windows | [CPU 内存清理 cpu-memory-cleanup](https://github.com/DreamSoul-AI/cpu-memory-cleanup) | 读取真实内存／进程，明确授权后整理工作集。产品仓维护完整技能和程序；正式CLI保留。[MCP候选与采用边界](docs/安装与使用.md#cpu-内存清理-cpu-memory-cleanup)。[发布版](https://github.com/DreamSoul-AI/cpu-memory-cleanup/releases/tag/v0.5.2) | [English](https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/main/docs/agent-skill/README.md) / [中文](https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/main/docs/agent-skill/README_zh.md) |
| Windows | [磁盘清理 disk-cleanup](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/skills/disk-cleanup/SKILL.md) | 盘点 Windows 磁盘并预览指定清理项。定向 Agent CLI 已开放源码，正式安装包待发布。 | [English](<docs/Installation and usage.md#disk-cleanup>) / [中文](docs/安装与使用.md#磁盘清理-disk-cleanup) |

外部产品仓技能及旧名迁移来源见[技能来源与本机变体](docs/Skill%20source%20ownership.md)。

### （十二）产品

[产品调研 Product Research](skills/product/README.md) 按问题选择产品发现、产品试用和产品分析三个步骤，可独立使用或连续执行。

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [AIOS 高保真起稿 aios-ux-draft](skills/product/aios-ux-draft/SKILL.md) | 实验版，按编号或文档用已发布组件起稿，核验离线演示，确认后私有归档并提审 | [English](skills/product/aios-ux-draft/references/README.md) / [中文](skills/product/aios-ux-draft/references/README_zh.md) |
| [产品功能设计 feature-design](skills/product/feature-design/SKILL.md) | 设计用户流程、状态和验收条件，写入可编辑 Figma 原型并回读 | [English](skills/product/feature-design/references/README.md) / [中文](skills/product/feature-design/references/README_zh.md) |
| [产品分析 product-analysis](skills/product/product-analysis/SKILL.md) | 分析已有试用材料、产品机制与设计取舍，形成有依据的研究结论 | [English](skills/product/product-analysis/references/README.md) / [中文](skills/product/product-analysis/references/README_zh.md) |
| [产品发现 product-search](skills/product/product-search/SKILL.md) | 从需求、产品或渠道发现竞品与替代方案，核实来源和获取入口 | [English](skills/product/product-search/references/README.md) / [中文](skills/product/product-search/references/README_zh.md) |
| [产品试用 product-trial](skills/product/product-trial/SKILL.md) | 从获取安装到实际使用与独立补测，交付报告和产物；按需测量交互操作成本 | [English](skills/product/product-trial/references/README.md) / [中文](skills/product/product-trial/references/README_zh.md) |

### （十三）设计

| 平台 | 技能 | 用途 | 说明 |
| --- | --- | --- | --- |
| Figma | [Figma 设计 figma-design](https://github.com/DreamSoul-AI/figma-design/blob/main/src/figma-design/SKILL.md) | 从前端复刻可编辑设计，并按实际结果验收原型（外部仓库，[正式发布](https://github.com/DreamSoul-AI/figma-design/releases/latest)，需访问权限） | [English](<docs/Installation and usage.md>) / [中文](docs/安装与使用.md) |

### （十四）研发

#### 1. 研究

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [文献调研 literature-search](skills/research/literature-search/SKILL.md) | 检索筛选文献，形成综述与跨论文可复用研究资产 | [English](skills/research/literature-search/references/README.md) / [中文](skills/research/literature-search/references/README_zh.md) |
| [论文分析 paper-analysis](skills/research/paper-analysis/SKILL.md) | 论文精读与分析 | [English](skills/research/paper-analysis/references/README.md) / [中文](skills/research/paper-analysis/references/README_zh.md) |
| [论文入库 paper-intake](skills/research/paper-intake/SKILL.md) | 核验并收录指定论文，维护索引及多目标同步交接 | [English](skills/research/paper-intake/references/README.md) / [中文](skills/research/paper-intake/references/README_zh.md) |
| [研究计划 research-plan](skills/research/research-plan/SKILL.md) | 从灵感形成研究计划与实验方案 | [English](skills/research/research-plan/references/README.md) / [中文](skills/research/research-plan/references/README_zh.md) |

#### 2. 开发

按[代码](skills/development/code/README.md)、[环境](skills/development/environment/README.md)、[仓库](skills/development/repository/README.md)与[部署](skills/development/deployment/README.md)组织源码；测试使用下表的独立 testing 仓库。

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [代码分析 code-analysis](skills/development/code/code-analysis/SKILL.md) | 同版源码分别交付架构与代码结构分析 | [English](skills/development/code/code-analysis/references/README.md) / [中文](skills/development/code/code-analysis/references/README_zh.md) |
| [代码设计 code-design](skills/development/code/code-design/SKILL.md) | 设计目标职责与文件布局，说明取舍和验收 | [English](skills/development/code/code-design/references/README.md) / [中文](skills/development/code/code-design/references/README_zh.md) |
| [开发计划 development-plan](skills/development/code/development-plan/SKILL.md) | 把软件需求变成可接手的实施阶段、验收和接续安排 | [English](skills/development/code/development-plan/references/README.md) / [中文](skills/development/code/development-plan/references/README_zh.md) |
| [FileScan 源码扫描 filescan](skills/development/code/filescan/SKILL.md) | 用节点表、关系表和源码位置支撑代码分析与存量改造 | [English](skills/development/code/filescan/references/README.md) / [中文](skills/development/code/filescan/references/README_zh.md) |
| [GitHub 仓库维护 github-maintenance](skills/development/repository/github-maintenance/SKILL.md) | 接回汇总，实施代码与配置修复及仓库收尾 | [English](skills/development/repository/github-maintenance/references/README.md) / [中文](skills/development/repository/github-maintenance/references/README_zh.md) |
| [GitHub 汇总 github-summary](skills/development/repository/github-summary/SKILL.md) | 接收固定版本经验原文，按接收方归并 | [English](skills/development/repository/github-summary/references/README.md) / [中文](skills/development/repository/github-summary/references/README_zh.md) |
| [公开网站部署 public-website-deployment](skills/development/deployment/public-website-deployment/SKILL.md) | 发布和更新静态网站，管理域名及迁移 | [English](skills/development/deployment/public-website-deployment/references/README.md) / [中文](skills/development/deployment/public-website-deployment/references/README_zh.md) |
| [Python 环境管理与排障 python-environment](skills/development/environment/python-environment/SKILL.md) | 检查、准备与诊断项目环境，优先复用已有环境 | [English](skills/development/environment/python-environment/references/README.md) / [中文](skills/development/environment/python-environment/references/README_zh.md) |
| [新建仓库 repository-setup](skills/development/repository/repository-setup/SKILL.md) | 按用途选模板，完成本地初始化与首次可验证交付 | [English](skills/development/repository/repository-setup/references/README.md) / [中文](skills/development/repository/repository-setup/references/README_zh.md) |
| [测试 testing](https://github.com/DreamSoul-AI/testing/blob/main/skills/testing/SKILL.md) | 组织 Web、接口、命令行及离线项目的测试计划、执行取证和报告（外部仓库，需访问权限） | [English](https://github.com/DreamSoul-AI/testing/blob/main/docs/testing-install.en.md) / [中文](https://github.com/DreamSoul-AI/testing/blob/main/skills/testing/INSTALL.md) |

### （十五）管理

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [招聘计划 recruitment-plan](skills/hr/recruitment/recruitment-plan/SKILL.md) | 准备渠道文案、启动条件和招聘交接 | [English](skills/hr/recruitment/recruitment-plan/references/README.md) / [中文](skills/hr/recruitment/recruitment-plan/references/README_zh.md) |
| [招聘启事 recruitment-posting](skills/hr/recruitment/recruitment-posting/SKILL.md) | 沿用团队现用版式，拟定候选人可读的岗位启事 | [English](skills/hr/recruitment/recruitment-posting/references/README.md) / [中文](skills/hr/recruitment/recruitment-posting/references/README_zh.md) |
| [招聘调研 recruitment-research](skills/hr/recruitment/recruitment-research/SKILL.md) | 查证可比岗位、公开薪酬和招聘渠道，保留来源 | [English](skills/hr/recruitment/recruitment-research/references/README.md) / [中文](skills/hr/recruitment/recruitment-research/references/README_zh.md) |

### （十六）金融

| 技能 | 用途 | 说明 |
| --- | --- | --- |
| [投资调研 investment-research](skills/finance/investment-research/SKILL.md) | 核对公司、交付与付费证据，形成投资初筛和尽调追问 | [English](skills/finance/investment-research/references/README.md) / [中文](skills/finance/investment-research/references/README_zh.md) |

## 三、工具 Tools

可单独调用或供技能复用的命令行与本地共享资源接入工具。

| 平台 | 工具 | 用途 | 说明 |
| --- | --- | --- | --- |
| Codex / VS Code / Windows | [Codex VS Code 通知 codex-vscode-windows-notify](tools/codex-vscode-windows-notify/) | Codex VS Code 任务完成后的原生 Windows 通知 | [English](tools/codex-vscode-windows-notify/README.md) / [中文](tools/codex-vscode-windows-notify/README_zh.md) |
| Grok Bot | [Grok Bot 命令行工具 grok-bot-cli](tools/grok-bot-cli/) | 启动本机安装的上游 CLI | [English](tools/grok-bot-cli/README.md) / [中文](tools/grok-bot-cli/README_zh.md) |
| 本地文件系统 | [多仓库共享资源接入 shared-repository-resources](tools/shared-repository-resources/) | 按配置复用目录资源；新示例使用 `shared/` 存储、`.shared/` 仓内入口 | [English](tools/shared-repository-resources/README.md) / [中文](tools/shared-repository-resources/README_zh.md) |
| Windows | [磁盘清理 disk-cleanup](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/README.md#使用) | 查看磁盘占用和清理候选，可按产品说明从源码安装。 | [English](<docs/Installation and usage.md#disk-cleanup>) / [中文](docs/安装与使用.md#磁盘清理-disk-cleanup) |
| 小米笔记 | [小米 Note xiaomi-note](tools/xiaomi-note/) | 在电脑编辑待办和随手记，通过小米云同步 | [English](tools/xiaomi-note/README.md) / [中文](tools/xiaomi-note/README_zh.md) |

## 四、定时任务 Automations

[任务总表](automations/README_zh.md) 集中维护现有定义、配置与验证范围；首次接入用 [自动化安装 automation-install](skills/automation/automation-install/SKILL.md)。仓库定义不代表已在使用者环境启用。

| 任务 | 用途 | 说明 |
| --- | --- | --- |
| [定时对话维护 scheduled-conversation-maintenance](automations/scheduled-conversation-maintenance/prompt.md) | 检查选定范围的对话关联及环境状态 | [English](automations/scheduled-conversation-maintenance/README.md) / [中文](automations/scheduled-conversation-maintenance/README_zh.md) |
| [定时电子邮件总结 scheduled-email-summary](automations/scheduled-email-summary/prompt.md) | 整理需处理、待跟进及重要知会的邮件 | [English](automations/scheduled-email-summary/README.md) / [中文](automations/scheduled-email-summary/README_zh.md) |
| [定时 GitHub 汇总 scheduled-github-summary](automations/scheduled-github-summary/prompt.md) | 汇总仓库变化、PR 与检查，并接续已授权维护 | [English](automations/scheduled-github-summary/README.md) / [中文](automations/scheduled-github-summary/README_zh.md) |
| [定时经验整理 scheduled-learning](automations/scheduled-learning/prompt.md) | 按配置来源增量整理经验，查重归类并保留依据 | [English](automations/scheduled-learning/README.md) / [中文](automations/scheduled-learning/README_zh.md) |
| [定时词库维护 scheduled-lexicon](automations/scheduled-lexicon/prompt.md) | 增量维护项目、仓库及个人词库 | [English](automations/scheduled-lexicon/README.md) / [中文](automations/scheduled-lexicon/README_zh.md) |
| [定时会议背景 scheduled-meeting-background](automations/scheduled-meeting-background/prompt.md) | 准备指定作者的当期会议背景 | [English](automations/scheduled-meeting-background/README.md) / [中文](automations/scheduled-meeting-background/README_zh.md) |
| [定时会议总结 scheduled-meeting-summary](automations/scheduled-meeting-summary/prompt.md) | 整理已结束会议的记录和总结，复用已有成果 | [English](automations/scheduled-meeting-summary/README.md) / [中文](automations/scheduled-meeting-summary/README_zh.md) |
| [定时工作总结 scheduled-work-summary](automations/scheduled-work-summary/prompt.md) | 从配置材料形成指定周期的工作总结草稿 | [English](automations/scheduled-work-summary/README.md) / [中文](automations/scheduled-work-summary/README_zh.md) |
| [定时工作区同步 scheduled-workspace-sync](automations/scheduled-workspace-sync/prompt.md) | 更新配置范围内已采用的工作区规则与技能工具 | [English](automations/scheduled-workspace-sync/README.md) / [中文](automations/scheduled-workspace-sync/README_zh.md) |

## 五、维护

[仓库约定](REPO.md) · [文档导航](docs/README.md)。

## 六、许可证

[Apache-2.0](LICENSE) · © 2026 DreamSoul。
