# Grok Bot 向 Windows 本机 Codex 投递

本流程适用于 Grok Bot 的任务实际运行在已登录 Codex 的 Windows 本机，并需向一个已有 Codex 对话投递消息。它复用 Codex CLI 的队列入口，不依赖 Grok Bot 的 Unix socket 桥接。

## 先确认命令实际运行在哪台机器

Grok Bot 云端执行环境、本机 Grok Bot 桌面应用和用户的 Windows 机器不是同一概念。若运行入口支持选择机器，按本次已确认的机器选择，不复用旧的办公室机器 ID。发送前在实际运行命令的环境核对：

```powershell
hostname
whoami
```

结果应与目标 Codex 桌面所在的 Windows 机器和登录用户相符。`D:` 路径或文件可见性不能代替机器身份核对；若路径报错，先判断命令是否跑在另一台机器或云端环境，不要改权限来掩盖路由错误。

## 找到当前安装的 Codex CLI

Windows Store 版 Codex 可从当前安装包动态取得可执行文件路径，避免照搬过期的 package version 或缓存目录：

```powershell
$packages = @(Get-AppxPackage -Name OpenAI.Codex)
if ($packages.Count -eq 0) { throw 'OpenAI.Codex package not found for this user' }
if ($packages.Count -gt 1) {
    $packages | Select-Object Name, Version, InstallLocation | Format-Table -AutoSize
    throw 'Multiple Codex packages found; choose the package matching the active desktop app'
}
$pkg = $packages[0]
$codex = Join-Path $pkg.InstallLocation 'app\resources\codex.exe'
if (-not (Test-Path -LiteralPath $codex)) { throw "Codex CLI not found: $codex" }
& $codex --version
& $codex queue --help
```

先核版本和 `queue` 帮助，再选目标。若当前用户无法读取该可执行文件，不要改 Store 权限或切到不明旧缓存；报告机器身份、实际路径和错误，并沿本机已经验证的入口处理。

## 单次投递与回读

1. 用当前可用的 Codex 对话读取入口核对完整 thread ID、目标标题及最新状态。发送给准确的既有对话，不用旧机器上的 ID 或仅凭标题猜测。
2. 按本次用户授权构造一条短消息，带唯一标记和发送时间。只运行一次：

```powershell
$thread = '<完整 Codex thread ID>'
$marker = 'GROKBOT-CODEX-' + [guid]::NewGuid().ToString('N')
$message = "[发送时间: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')] [$marker] <合成消息>"
& $codex queue --thread $thread --message $message
```

3. 记录实际机器、用户、Codex 版本、thread ID、唯一标记、队列返回的消息 ID、退出码和时间。随后用 Codex 对话读取入口在同一目标中查找标记。结果未知时先回读，确认没有投递后才决定是否重试；不要因超时或回执缺失直接重复发送。

## 分开判定结果

| 证据 | 能证明什么 | 不能单独证明什么 |
| --- | --- | --- |
| 命令退出码为 0，返回 queued 消息 ID | CLI 接受了本次队列请求 | 目标 transcript 已出现消息、目标 Agent 已运行或已回复 |
| 准确 thread 的 transcript 出现完整唯一标记 | 消息已进入该 Codex 对话的可见记录 | 对话已被唤醒或 Agent 已处理 |
| 目标出现本轮新运行，并有对应回复 | 该轮目标 Agent 已处理并回复 | 其他机器、版本、目标或消息路径同样可用 |

空闲对话中看见 `userMessage` 但没有新运行和回复，只算已进入对话记录，不算唤醒或往返成功。若要检验回复，需在授权的合成测试中等待并读取同一目标的新回合；不要把队列回执、CLI 结束码、旧回复或发送者自述记成回复证据。

## 不要混为一谈的入口

- `codex.exe queue --thread ... --message ...`：本机 Codex CLI 向指定 Codex 对话排入消息。本轮只验证到队列与 transcript 可见的范围。
- `gbot codex send`：Grok Bot CLI 的 Codex socket 路由，入口、支持平台和故障范围不同。该 Windows `queue` 实测不能据此证明它可用；反过来，socket 错误也不代表本机 Codex CLI 队列不可用。
- Grok Bot 对自身线程的 `send`/`thread`：是 Grok Bot 会话收发，不是 Codex 对话的反向投递。

出站安全软件（如 Windows 防火墙/Defender、360、火绒、企业 EDR 等，不限于单一厂商）、离线沙箱身份（如 `CodexSandboxOffline` 调用 `gbot` 会触发 Windows DPAPI 无法解开宿主凭据或无法读取 Store 包，排查顺序保持「先核 `whoami` 与审批状态 → 再核系统与第三方防火墙/安全软件 → 最后核登录与队列」）、Codex 登录、CLI 认证、目标对话读取和队列能力分别排查。不得读取或打印认证文件、令牌或会话凭据；不得为测试更改永久权限、安装或更新软件，也不得代替用户处理审批。
