# 技能来源与本机变体

安装前先查当前宿主实际加载的技能目录与来源。下表给出容易混淆或已迁移的入口。公开 Knowledge 分发以[项目首页](../README_zh.md)列出的正式源为准。其他来源按其原入口更新。

| 技能 | 当前来源与用途 |
| --- | --- |
| `grok-bot`（旧名 `grok-bot-cli` / `gorkbot`） | Knowledge 正式分发 [grok-bot 技能](../skills/grok-bot/SKILL.md)及[配套上游 CLI 启动器](../tools/grok-bot-cli/README_zh.md)。旧名 `grok-bot-cli` 与本机旧拼写 `gorkbot` 均统一迁移至 `grok-bot`。 |
| `grok-build`（已合并 `cursor`） | Knowledge 正式分发 [grok-build 技能](../skills/grok-build/SKILL.md)，覆盖独立 Grok Build CLI（1.x 与统一版 2.x）及过渡期 `cursor-agent` 兼容入口；原独立 `cursor` 技能已合并入该技能。 |
| `cpu-memory-cleanup` | [产品仓](https://github.com/DreamSoul-AI/cpu-memory-cleanup)维护Skill／运行时／发布；Knowledge只发现与引导。保留v0.5.2正式CLI，MCP候选及正式切换条件见[采用说明](安装与使用.md#cpu-内存清理-cpu-memory-cleanup)。 |
| `disk-cleanup` | [产品仓](https://github.com/DreamSoul-AI/disk-cleanup)维护完整 Skill、程序和发布；Knowledge 只保留[薄入口](../tools/disk-cleanup/README_zh.md)。MCP 固定修复候选待同版复核、产品集成与发布，不进入本仓技能全量安装。 |
| `agent-task-manager` | 由 [Task Manager 产品仓](https://github.com/DreamSoul-AI/task-manager/tree/main)维护运行时与[完整技能](https://github.com/DreamSoul-AI/task-manager/tree/main/skills/agent-task-manager)。按产品仓的打包与安装说明更新本机。 |

`personal-log` 使用 Knowledge `main` 的[正式技能](../skills/personal-log/SKILL.md)。各使用者从[空白模板](../skills/personal-log/references/local-profile.template.md)或既有个人文件配置日志；原个人分支安装切换来源时保留本地定制，真实本机配置不随技能发布。

## English

Check the path and source the host actually loads before installing or updating a skill.

Use Knowledge `main` for the [released personal-log skill](../skills/personal-log/SKILL.md). Each user configures their log with the [blank template](../skills/personal-log/references/local-profile.template.md) or an existing personal file. Preserve local profiles and customizations when switching from a personal branch; do not distribute them.

| Skill | Source and use |
| --- | --- |
| `grok-bot` (formerly `grok-bot-cli` / `gorkbot`) | Knowledge ships the canonical [grok-bot skill](../skills/grok-bot/SKILL.md) and [companion upstream CLI launcher](../tools/grok-bot-cli/README.md). Legacy `grok-bot-cli` and local `gorkbot` both migrate to `grok-bot`. |
| `grok-build` (merges `cursor`) | Knowledge ships the canonical [grok-build skill](../skills/grok-build/SKILL.md) covering standalone Grok Build CLI (1.x and unified 2.x) plus transitional `cursor-agent` compatibility; the former standalone `cursor` skill is merged here. |
| `cpu-memory-cleanup` | The [product repository](https://github.com/DreamSoul-AI/cpu-memory-cleanup) owns the Skill, runtime and releases. Knowledge provides discovery/guidance. Keep the released v0.5.2 CLI; see [MCP candidate and adoption gates](<Installation and usage.md#cpu-memory-cleanup>). |
| `disk-cleanup` | The [product repository](https://github.com/DreamSoul-AI/disk-cleanup) owns the full Skill, runtime and releases. Knowledge provides a [thin discovery guide](../tools/disk-cleanup/README.md). The pinned repaired MCP candidate awaits same-version review, product integration and release, outside Knowledge batch Skill installation. |
| `agent-task-manager` | Install the [skill and runtime](https://github.com/DreamSoul-AI/task-manager/tree/main/skills/agent-task-manager) using the [Task Manager repository](https://github.com/DreamSoul-AI/task-manager/tree/main) instructions. |
