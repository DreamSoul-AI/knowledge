---
name: workspace-management
description: 作为工作区与 Knowledge 能力的管理入口，按首次准备、已有工作区同步、技能首装或已采用能力更新分流，并接续缺失依赖。适用于希望从一个入口选择安装或更新路径的请求，实际执行复用现有专门技能。
---

# 工作区管理 workspace-management

先按当前目标选择下表入口，沿同一目标、模式、范围和已有授权执行，不把检查变成安装。用户已明确指名专门技能时可直接使用，不要求额外经过管理入口。

| 本次要做什么 | 实际入口 |
| --- | --- |
| 第一次准备 Workspace，包括没有本地检出 | 工作区安装 workspace-install，复用Knowledge 安装 knowledge-install 的模板及必要依赖首装 |
| 同步已存在的 Workspace 的目录和资料 | workspace-sync |
| 维护一个或多个工作区、采用模板规则或统筹已采用能力更新 | workspace-maintenance |
| 首装 Knowledge，或整套首次准备 Workspace＋Knowledge | Knowledge 安装 knowledge-install |
| 只检查／更新已采用的技能或工具 | knowledge-update |

先找实际可读的依赖安装目录，读取所选技能；缺少依赖时，仅在本轮授权包含安装的情况下用宿主 skill-installer 从同一固定正式来源补齐完整包。仅检查时，可直接读取可访问的固定正式包，完成能做的只读检查并说明剩余缺口。独立安装本技能不等于依赖已装好。[双语路由与补依赖用法](references/README_zh.md)给出公开入口和具体接续，不能只尝试一个不存在的同级路径就停下。

没有私有 Workspace 权限时，首次安装仍可接通公开 Knowledge，分别报告 Workspace 未装及恢复条件；已有 Workspace 同步的缺源只影响对应层。保留已有技能、人工内容和个人配置，实际结果与下一步沿执行技能回读，不用一句“已交给另一技能”代替验收。本技能没有安装器，也不是 `workspace-management install` 这类宿主嵌套命令。
