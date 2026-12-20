# Windows 安装和排错

## 已安装的入口

先在未来执行任务的终端核对命令和来源。`Get-Command -All` 可找出同名程序和别名。版本检查与具体宿主身份一起记录。

```powershell
Get-Command agy -All -ErrorAction SilentlyContinue | Select-Object Name, CommandType, Source
if (Get-Command agy -ErrorAction SilentlyContinue) { agy --version; agy --help }
[System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture
```

App 通过启动器中的 Google Antigravity 入口、已安装的应用或实际进程核对。能取得目标可执行文件时可读其 `VersionInfo.ProductVersion`。收到 `agy --version` 只证明 CLI 入口可启动。使用普通交互终端复查已经安装的产品时，沿用户的既有 Windows 登录即可。受限执行器可能具有不同的用户目录、代理、凭据权限和标准输入。

## 桌面 App

到 [官方下载页](https://antigravity.google/download) 选择 **Antigravity App** 与实际 Windows 架构。Windows App 的官方安装条件为 Windows 10 64 位或 Windows 11。用户已要求安装时运行对应的官方 `.exe`，按向导完成。启动 App 后按账号类型走 Google 登录。个人和组织账号的可用入口按 [官方认证说明](https://antigravity.google/docs/install/) 核对。需要人为完成的登录或组织审批交给使用者。安装完成到实际 App 新建一条合成对话，回读该窗口里的消息和答案。 [官方 Windows 安装步骤](https://antigravity.google/docs/getting-started/#download-and-install)

## CLI 与 PATH

Google 为 Windows 提供 PowerShell、CMD 两种安装入口。执行安装前在 [官方 CLI 安装页](https://antigravity.google/docs/getting-started/?tab=cli) 核对当天的命令和下载域名。在需要审阅脚本的环境，先将官方脚本保存到本轮临时目录供检查，确认安装已授权后沿允许的官方方式运行。安装完成后新开当前账号的终端，核对 `agy --version`、命令来源与安装前基线。

默认 Windows CLI 程序目录为 `%LOCALAPPDATA%\agy\bin`。用实际可读路径调用 `agy.exe --version` 来区分 PATH 和二进制本身的问题。修复 PATH 前确认是当前进程、用户变量还是宿主管理的路径。临时验证可用完整路径。需要持久修复时，只在已获授权的用户范围追加并回读。`agy install --help` 所示的子命令配置环境路径和 shell 设置；需要只修 PATH 时先核对本机是否提供 `--skip-aliases`、`--dir` 及实际修改范围。安装、更新和 PATH 调整分别验收。更新发生锁或只读目录错误时，先核实活动进程、安装来源和会话状态，再沿官方故障指引处理。 [CLI PATH 与更新故障](https://antigravity.google/docs/cli/troubleshooting/)

### 多个 Codex 二进制

Antigravity 桥接运行的 `codex.exe` 可能来自桌面 App、独立 CLI 或 VS Code 扩展。先查看 `Get-Command codex -All`，在桥接实际执行身份下核对选中的完整路径、`--version` 和所需子命令的 `--help`。已有经过验证的显式配置优先。同机桌面 App 附带的 CLI 可访问、能力匹配且已验证可以使用目标会话时，优先选它；扩展内置版本可保留给它原本服务的宿主。WindowsApps 下的包路径随版本改变，使用该路径时从当前安装定位，访问受限时沿已授权的 CLI 安装入口核对。 [Codex CLI 命令参考](https://learn.chatgpt.com/docs/developer-commands?surface=cli)

路径能读和版本较新不是桥接可用的充分条件。需要桌面 Codex 时，动态定位当前 WindowsApps 中的实际安装，核对 `queue`、`exec resume` 等本轮所需命令及同一目标的可访问性；在已授权的隔离验收中优先实测该入口。不要按包目录字符串排序推定正确版本，也不要因扩展内置版本能退出0就替代目标会话验收。记录桥接实际选中的路径和版本，保留已验证显式配置，不擅自改全局 PATH 或其他宿主配置。

## 首次启动和登录

在有真实键盘输入的终端运行 `agy`，按登录入口和首次启动向导处理。配色页面的代码、警告和报错属于视觉预览。默认终端颜色和 Inline 显示方式可先用于基本验证。工作区信任是单独的持久设置，限于明确同意的目录。用户选择 `No, exit` 时，记为在目录信任阶段退出；即使外层退出码为 0，也要查有无实际任务回执。

App 与 CLI 在同一可访问的本地身份中可能复用登录。Windows Credential Manager 不可用、出现登录选择界面、或 ACP 返回 `Authentication required` 时，先核对当前宿主身份，再在用户原本登录的环境用同一合成目标做对照。仅记录身份类型和错误类别，凭据仍由官方登录流程处理。 [Google 登录说明](https://antigravity.google/docs/install/?tab=cli) · [凭据存储排错](https://antigravity.google/docs/cli/troubleshooting/#authorize-keyring-permissions)

Windows 安装条件与终端沙箱条件分别核对。Google 当前文档将 CLI 原生终端沙箱的 Windows 支持限定为带相应更新的 Windows 11 24H2 或更新版本，且安装了2026年8月或之后的相应更新。在不满足条件的环境里，即使参数被接受，也要核对能否实际启用终端沙箱。回执落盘遇到受限目录时，可用工具的标准输出和已有外层收集能力取证。 [Google 终端沙箱](https://antigravity.google/docs/sandbox/?tab=cli)


上述条件必须在实际执行宿主核对，不能只看 `--sandbox` 被帮助列出或请求退出0。记录系统build/更新、CLI版本与参数支持，并用获准合成范围内的实际工具事件/隔离结果确认终端沙箱确实应用；只要求“不调用工具”的回复不能证明终端命令受沙箱约束。参数被忽略、宿主不支持或没有隔离证据时，报告沙箱未验，不默默移除参数、提升权限或给受控路径判通过。仅版本发现或安装检查仍可完成独立部分，不因此发新模型请求。
