---
name: antigravity-cli
description: 通过本机 Google Antigravity CLI 新建或接续已授权任务并回读结果，也可沿已接入的桌面本地 Stdio MCP 桥接向 Codex 交办。适用于定向调用、会话核对与接入排查。
---

# Antigravity 调用 antigravity-cli

## 确认目标

定位本机的 `agy`，用 `agy --version`、`agy --help` 核对当前命令。确定是新建 CLI 会话还是接续指定 ID，核对该会话的宿主、项目、实际工作目录及已有运行身份。续聊使用原身份和目录。登录不可用时留实际错误，沿正常登录入口由用户处理。不同入口的 ID 即使格式相同，也要用各自的会话证据区分。

CLI 缺失、PATH或首次认证需处理时，先查当前宿主已采用的 `antigravity-setup`；同根可核 `../antigravity-setup/SKILL.md` 是否可读。可用才交环境问题和已有回执，返回后从未完成任务接续，不循环互调或重复发成功请求。未采用时按官方安装/登录入口给具体缺口或在已有授权内处理，不强制安装另一技能。

只传本次授权给 Antigravity 的材料。说明任务、允许的读取与写入、要回交什么，以及执行边界。首次验证用空目录和合成提示。读写、外部操作和工具权限沿本次授权，按本机实际支持的沙箱及模式执行。

## 发任务与接续

在确定的目录内运行。下面示例以当前CLI帮助支持相关参数且本机终端沙箱已核有效为前提。Windows 前置及核验见[沙箱前置](references/session-and-diagnostics.md#终端沙箱前置)。参数不支持、被忽略或实际隔离未证时，不直接去掉 `--sandbox` 继续；保留受控执行缺口。用实际任务替换示例，接续时填写已核对的 CLI 会话 ID。

```powershell
agy --sandbox -p "<本轮任务>" --output-format json --print-timeout 60s
agy --sandbox --conversation "<已有 CLI 会话 ID>" -p "<本轮接续>" --output-format json --print-timeout 60s
```

- 新建时保存返回的 `conversation_id`、项目和目录，以及能定位此次发送的本地任务标记。指定接续时直接使用 `--conversation`，避免 `--continue` 挑到最近的其他会话。
- 同时核对退出码、`status`、会话 ID 和实际 `response` 或所请求的产物。空响应、缺失证据或回执 ID 不同需要继续核实。需要辨认工具事件时使用 `stream-json`，查看最终结果与相关工具回执。
- 发前检查同一任务是否已经投递或在跑。出现超时、结果不明或 ID 拒绝时，先核对原会话或已有回执。没有证据证明未投递时不重发。明确无法接续时报告原因，保持目标 ID，另建或改投需要新的用户决定。

桌面同 ID 接续、ACP 无历史重放探测或 Antigravity → Codex 反向诊断，见 [会话归属与诊断](references/session-and-diagnostics.md)。[官方 Headless 命令](https://antigravity.google/docs/cli/headless/)

若本次明确使用 Antigravity 桌面已接入的本地 Stdio MCP 向 Codex 交办，使用同一参考中的[桌面桥接操作](references/session-and-diagnostics.md#桌面桥接操作antigravity--codex)。这与向 agy 的 CLI ID 派发是两条路径，不混用 ID 或把消息入队当成任务完成。桥接安装与权限准备交已采用的 `antigravity-setup`，不在操作阶段改生产配置。

**严禁使用 Computer Use 或浏览器去点击、读取或操作 Antigravity 桌面窗口来发消息。** 当 Codex 需要向 Antigravity 桌面原对话回传消息、审阅请求或结果，且 CLI/ACP 无法直推桌面原 ID 时，直接向双方约定的固定共享交接文件（如 `.tmp/antigravity-codex-bridge/collab-sync.md`）末尾**只追加不覆盖**写入带北京时间、方向、唯一消息 ID 和正文的条目，由 Antigravity 侧读回。
