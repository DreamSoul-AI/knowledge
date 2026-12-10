---
name: antigravity-setup
description: 安装、更新或排查 Google Antigravity 桌面 App 与 agy CLI，核对首次启动、登录、PATH 和实际入口。用于本机接入与验收，已有会话的任务派发交由 Antigravity CLI 接入流程。
---

# Antigravity 安装 antigravity-setup

## 先选使用入口

- 用户要在 Antigravity 图形界面新建、查看或续聊时，核对 **桌面 App**。用户要让 Codex 从终端派发任务时，核对 **Antigravity CLI** 的 `agy`。根据实际目标决定是否需要两者。IDE 扩展、独立 IDE 和 SDK 各有官方入口，按用户明确选定的宿主处理。 [Google 安装入口](https://antigravity.google/docs/getting-started/)
- 先检查机器架构、目标入口是否已装，以及预期调用的宿主能看到哪个版本、可执行文件和登录状态。安装健康时直接做验收。Windows 的选包、PATH、首次启动和权限问题见 [Windows 安装和排错](references/windows.md)。
- 产品安装、登录、目录信任和命令审批是不同步骤。仅执行用户本轮要求的安装或修复，保留原有登录及权限配置。遇到受管程序、账号或持久信任的边界，沿相应平台入口处理。

安装与接入已健康、用户转而要求派发任务时，先查当前宿主技能目录中的 `antigravity-cli`；同一技能根下可核对 `../antigravity-cli/SKILL.md` 是否实际可读。可用才交任务与已有版本/身份/目录回执，不重新安装或重复做已成功的合成请求。未采用该技能时按现有CLI和官方用法完成本轮明确范围，不强制双装。

## 按目标验收

检查版本只能确认可执行入口。还要用实际宿主验证登录，再用合成任务核对新对话 ID、退出状态和实际回复。用户关心图形界面时，核对该界面的原对话是否真的显示新增消息。技能候选、实际安装和实际可用分别记录。完整验收及故障判读见 [验收和接入边界](references/verification.md)。
