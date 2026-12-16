# 技能来源与本机变体

安装前先查当前宿主实际加载的技能目录与来源。下表给出容易混淆的入口。公开 Knowledge 分发以[项目首页](../README_zh.md)列出的正式源为准。其他来源按其原入口更新。

| 技能 | 当前来源与用途 |
| --- | --- |
| `cursor` | 本机技能调用 Cursor Agent CLI 交办、接续和验收。本机技能随原接入来源维护，Knowledge 当前未分发该技能。 |
| `grok-build` | 本机技能调用独立 Grok Build CLI 发起、接续和验收。Knowledge 的 [Grok](../skills/grok/SKILL.md) 提供路线选择与无本机技能时的接续说明。 |
| `agent-task-manager` | 由 [Task Manager 产品仓](https://github.com/DreamSoul-AI/task-manager/tree/main)维护运行时与[完整技能](https://github.com/DreamSoul-AI/task-manager/tree/main/skills/agent-task-manager)。按产品仓的打包与安装说明更新本机。 |
| `gorkbot` / `grok-bot-cli` | `gorkbot` 是本机 Grok Bot 入口。Knowledge 继续分发正式的 [grok-bot-cli 技能](../skills/grok-bot-cli/SKILL.md)及[配套工具](../tools/grok-bot-cli/README_zh.md)。升级前按[采用说明](../skills/knowledge-update/references/adoption.md)核对任务使用的路径，保留已采用的本机变体。 |

## English

Check the path and source the host actually loads before installing or updating a skill.

| Skill | Source and use |
| --- | --- |
| `cursor` | Local skill for dispatching and verifying work through the Cursor Agent CLI. Update it from its original local setup source. Knowledge does not currently distribute it. |
| `grok-build` | Local skill for the standalone Grok Build CLI. Knowledge’s [Grok entry](../skills/grok/SKILL.md) explains when to use Build and how to resume with the CLI if the local skill is unavailable. |
| `agent-task-manager` | Install the [skill and runtime](https://github.com/DreamSoul-AI/task-manager/tree/main/skills/agent-task-manager) using the [Task Manager repository](https://github.com/DreamSoul-AI/task-manager/tree/main) instructions. |
| `gorkbot` / `grok-bot-cli` | `gorkbot` is a local Grok Bot entry. Knowledge ships the canonical [grok-bot-cli skill](../skills/grok-bot-cli/SKILL.md) and [companion tool](../tools/grok-bot-cli/README.md). Follow the [adoption guide](../skills/knowledge-update/references/adoption.md) to preserve the local entry when updating. |
