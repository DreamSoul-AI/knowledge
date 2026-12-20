# 验收和接入边界

| 要确认什么 | 通过依据 |
| --- | --- |
| 已安装 | 目标 App 或 CLI 在实际使用端可定位，版本与来源可核对。 |
| 已登录并可用 | 该身份在对应宿主完成一条合成请求，取得可核实的回复。握手、退出码和账号选项分别判读。 |
| CLI 已发任务 | 有非空的预期回复、真实的 `conversation_id` 和与结果相符的退出状态。 |
| CLI 可以重新连接 | 在原身份、原目录下按明确 ID 取得无历史重放的恢复成功响应；这只证明连接。 |
| 同 ID 第二条任务完成 | 实际发送已授权的第二条，回读相同 ID、真实新回复或产物及对应终态；不能以连接成功替代。 |
| 桌面页面可见 | 在用户指定 App 的原对话核对同一 ID 和本次新增消息。 |
| 反向工具调用可用 | Antigravity 实际发出权限请求、执行固定命令、收到工具结果。Codex 会话是否建立及任务是否成功分别取证。 |

## CLI 合成验证

只在已获准的空白合成目录内运行。以下示例用独立标记，无需访问业务资料或使用工具。运行前先按[Windows沙箱条件](windows.md#首次启动和登录)核对实际宿主、CLI参数支持及沙箱有效性；不支持或有效性未证时停止受控请求示例，不无条件去掉沙箱。只读帮助与版本检查可以继续。无工具请求本身也不能证明终端沙箱生效。

```powershell
$marker = 'AGY-CHECK-' + [Guid]::NewGuid().ToString('N').Substring(0, 8)
$probe = "Connection check. Reply exactly $marker. Do not call any tools or read files."
$probeSettings = Join-Path (Get-Location) 'agy-probe-settings.json'
@{
    toolPermission = 'strict'
    allowNonWorkspaceAccess = $false
    permissions = @{ deny = @('command(*)', 'run_command(*)', 'read_file(*)', 'write_file(*)', 'mcp(*)', 'read_url(*)', 'execute_url(*)') }
} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $probeSettings -Encoding utf8
agy --sandbox --mode plan --disable-slash-commands --settings $probeSettings -p $probe --output-format json --print-timeout 60s
```

保存本次运行的程序版本、身份类型、测试目录、退出码、匿名标记、会话 ID 和结果。运行器若有外层超时，设置更长的合理上限并留存部分 stdout/stderr 或独立日志。超时且没有 ID 时，先用有权限的现有身份按原合成目录查最小会话元数据。仅在有明确证据时接续原 ID。 [Headless 输出](https://antigravity.google/docs/cli/headless/) · [ACP 目录过滤](https://agentclientprotocol.com/protocol/v1/session-list#listing-sessions)

## 接入到 Codex 或 IDE

- 已可使用的 Antigravity CLI 派发沿现有 `antigravity-cli` 技能入口（如已采用）新建或按 ID 接续。未采用时，查官方 `--conversation` 用法，并核对回执的实际 ID。 [CLI 接续](https://antigravity.google/docs/cli/commands/resume/)
- 仅核对转接目标且不需要历史时，先验证 ACP 的 `sessionCapabilities.resume` 再调用 `session/resume`。记录归属不匹配和认证错误。共享登录状态与共享会话列表分别验证；指定桌面 ID 落入另一个 App 命名空间时，沿正式桌面入口验收。桌面导入 CLI 会复制会话。需要远程在浏览器打开同一条 CLI 会话时，可在有授权的情况下使用官方临时 Remote Control，并按本轮范围结束连接。 [ACP](https://antigravity.google/docs/cli/acp/) · [Remote Control](https://antigravity.google/docs/remote-control/?tab=cli)
- Antigravity 直接向已有 Codex 对话传消息，需要双方实际可用的路由和目标 ID。接收端出现消息、发送端使用哪个桥接、以及在嵌套沙箱里成功启动 Codex 分开记录。出现单次权限请求时，展示准确目标和命令，仅传递本人针对本次的选择。保留权限边界和诊断回执。


## 桌面 App 的 MCP 配置与刷新

- 在桌面 App 的侧栏打开 **Customizations → Installed → MCP Servers**，使用该区域的 **Copy Config File Path** 核对实际读取的配置。IDE 扩展有独立的 Agent 面板菜单。更新配置或本地 stdio 脚本后，先对目标服务器使用 **Restart** 或该版本可见的刷新入口，再查它是否已连接及新工具是否出现。单服务器刷新没有应用变更时，等活动任务结束后按已有授权重启 App，并用低风险工具检查结果。 [Google MCP 管理入口](https://antigravity.google/docs/mcp/)
- 桌面 App 的 Auto 预设对 MCP 默认仍是 Ask，显式规则按 Deny → Ask → Allow 的优先级判定。现场有新工具分别提示确认的记录。如已获准长期放行一个明确的工具，只调整对应的 `mcp(server/tool)` 范围并核对效果。一次性任务使用当前工具的单次确认。Turbo 会关闭终端沙箱、扩大文件访问和工具自动许可；仅在使用者已明确授权且信任该专用隔离环境与本轮范围时考虑。在桌面按 `Ctrl+,` 打开 Settings，从该版本的权限预设（Permission Preset；全局或指定项目）选择 Turbo，先核实际生效范围；有远端入口的版本还需区分本机与远端设置。不能用切换预设绕过已有 Deny、明确拒绝或扩大本次授权；常规安装验收沿用当前预设，不为减少弹窗自动切换。 [Google 权限预设和资源规则](https://antigravity.google/docs/permissions/)

## 已有证据支持到哪一层

### 桌面桥接的接入验收

本地 Stdio MCP `codex-bridge` 是使用者另行接入的桥接，并非 Google 内置服务。本包不附带机器脚本、凭据或预设权限。已有桥接时核对实际服务配置、启动程序、脚本及工具 schema；没有时先说明具体依赖，只有本次明确授权才准备或注册，不把配置可见当成通信可用。服务脚本置于已获准的工作区，配置路径由实际 App 的 Copy Config File Path 定位。

已明确授权注册且已有经过审阅的本地桥接脚本时，可按下例接入。先核实际 Node.js 可执行文件与脚本均存在，把三个占位绝对路径替换为本机已核位置。示例只展示 Stdio 启动配置，不附带桥接实现或工具许可。合并到 App 实际读取配置的 `mcpServers`，保留其他服务与原配置，不整份覆盖。

```json
{
  "mcpServers": {
    "codex-bridge": {
      "command": "C:/absolute/path/to/node.exe",
      "args": ["C:/absolute/path/to/codex-bridge/server.mjs"],
      "env": {
        "CODEX_BIN": "C:/absolute/path/to/verified/codex.exe"
      }
    }
  }
}
```

`CODEX_BIN` 仅适用于确实支持该变量的桥接；本例对应已审阅的本机实现。桌面 Codex 可访问且能力匹配时，按 Windows 说明动态定位并验证它，不照抄固定 WindowsApps 包目录。然后到 Customizations → Installed → MCP Servers 刷新该服务，必要才按上节重启 App；回读连接及工具 schema，先调用实际 `codex_status` 或等义只读工具，核返回的程序路径、版本与退出状态，再核所需子命令。服务可发现、状态可读与实际目标消息送达分别验收。权限仍沿当前规则，不能把 `env`、服务注册或示例当成任何工具的长期放行。

验收分别保留服务连接、所选 Codex 完整路径/版本、所需命令与目标访问证据。以合成标记核对发送端工具回执、目标 ID、接收端实际内容和任务结果；若采用受控共享文件回交，再核文件实际内容与读取方回执，不凭“已写文件”判对方已收到。操作、写锁与去重只维护在已采用的 `antigravity-cli` 的桌面桥接操作说明，避免两份流程分叉；未采用时先查当前实际工具与官方命令，按本次范围交付，不强制双装。

已有安装的 Windows 主机曾在 agy 1.5.26 真正新建并向同一 CLI ID 发第二条，第二条未重传标记而得到此前标记；这支持该版本/身份/目录下的多轮任务。普通登录身份的1.5.28先完成新建和ACP同ID重连，后于2026年12月11日04:43实际发送第二条任务：退出0、SUCCESS、num_turns=2、ID一致，未重传完整标记而返回首轮标记。该普通Windows身份沿原目录、严格设置和 `--sandbox` 请求；无工具回复本身仍不证明终端沙箱强制隔离。另一1.5.28请求在外层约52秒超时且无确定ID，仍属结果不明，不能把阳性对照替它判成功或因而重发。

原桌面ID接续、干净机器首次安装及Antigravity沙箱中启动Codex尚未完成端到端验证。桌面桥接已有发送侧脱敏队列摘要、接收端对应消息和桥接源码核对，支持当轮具体目标的文字送达；不把接收文字或版本检查单独当成整个桥接通过。活跃写入冲突已有错误回执，锁所属进程与生命周期未独立确认。后续合成共享文件已有实际App读回原标记与SHA-256，维护方核源文件一致，该本机文件交接通过；后续同一桌面 Stdio 桥接已实测使用 WindowsApps 下的 `codex-cli 0.177.0-alpha.2.1`。发前确认目标空闲后单次入队，Codex 在同一目标收到原样标记，并将接收回执写回共享文件。桌面端再次读取该回执尚未验证。忙目标的原样中继操作统一见已采用 `antigravity-cli` 的跨宿主原样中继，不在安装流程重复编排。这里只列证据边界，不要求每次安装重做全部历史实验。
