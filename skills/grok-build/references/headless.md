# Grok Build Headless 调用与回读

## 检查当前安装

```powershell
$grok = (Get-Command grok -CommandType Application -ErrorAction Stop).Source
& $grok --version
& $grok --help
& $grok update --check
```

`--version` 确认可执行文件的身份。厂商公告中的大版本与本机所在稳定渠道的可下载版本可能不同。需要登录时沿本机支持的登录方式，授权代码和凭据交给厂商登录流程。

## 启动或接续

下例假定 `$workDir` 是已核对且获准的绝对目录，`$task` 是任务正文，`$logDir` 是单独准备的日志目录。工具名和参数先对照本机帮助与当前输出。已在 Windows 的独立 Grok Build CLI 1.0.97 上验证 `read_file,list_dir,write,search_replace` 文件工具及目录许可。

```powershell
$workDir = (Resolve-Path -LiteralPath $workDir).Path
$toolPath = $workDir.Replace('\', '/')
$runId = [guid]::NewGuid().ToString()
$events = Join-Path $logDir 'events.jsonl'
$errors = Join-Path $logDir 'stderr.txt'

& $grok --cwd $workDir -p $task --session-id $runId --output-format streaming-json `
    --permission-mode default --allow "Write($toolPath/**)" --allow "Edit($toolPath/**)" `
    --tools 'read_file,list_dir,write,search_replace' `
    --disallowed-tools 'search_tool,use_tool,run_terminal_command,web_search,web_fetch' > $events 2> $errors
$runExit = $LASTEXITCODE
```

只读审阅保留读取所需工具并去掉写许可。确有需要时按本机支持追加更窄的授权。`--prompt-file` 在本机实测可以单独进入无界面调用，与 `-p` 互斥。要接续上一轮，把设置新会话 ID 的参数替换为 `--resume $runId`，在同一工作目录保留调用与结果证据。

## 检查终止状态

查看 JSON 输出的最终结果或 JSONL 的终止事件、工具状态和 stderr。Windows 1.0.97 已实测：

- `end` 的 `stopReason` 可能是 `cancelled`。无界面写入请求遭拒时，即使退出码为 0，也应检查工具回执和实际产物。
- `error` 以及 stderr 的 HTTP 429 或 `free-usage-exhausted` 可与已完成的文件同时出现。保全草稿，记录具体受阻模型和已验证的产出。
- CLI 允许精确的 `Write(目录/**)` 和 `Edit(目录/**)`。遇到授权提示，先核对目录和许可匹配，再决定是否接续。权限配置不替代文件系统隔离。

官方入口供核对当前版本支持范围。[Terminal UI](https://docs.grok.com/build/overview) · [Headless 调用](https://docs.grok.com/build/cli/headless-scripting) · [会话](https://docs.grok.com/build/features/sessions) · [权限](https://docs.grok.com/build/features/permissions)

## 版本更新、统一渠道迁移与 Windows 连通排障

1. **三套 CLI 关系与升级回退**：
   - 官方已将旧版 `grok`（1.x）与 `cursor-agent` 合并为统一版 **Grok Build CLI 2.x**；`grok-bot`（`gbot`）为独立 npm 工具，不随 `grok update` 联动更新（Windows PowerShell 5.1 需用 `npm.cmd` 单独升级）。
   - 仅检查或升当前稳定渠道小版本：`grok update --check` / `grok update`。
   - 迁移到统一版 2.x：`grok update --channel unified`（或从 Cursor 侧跑 `cursor-agent.cmd update --channel grok`），完成后用 `grok --version` 核对版本为 `2.x` 并跑一次最小只读烟测核对参数兼容；需回退时运行 `grok update --legacy-stable`（不支持该参数时用 `grok update --stable`）。
   - 不建议静默自动升级派工 CLI；手动或按周升级后必须复验最小只读调用。
2. **Windows 连通与鉴权三层排障**：
   - 先核 `whoami`：若处于 `CodexSandboxOffline` 等离线沙箱身份，无权访问 `C:\Users\Administrator\.grok\auth.json` 且无外网，不能据此判定用户未登录；若自动审批因「工作区额度不足」拒绝提权，当轮直接提示用户切换审批/完全访问开关。
   - 再核本机防火墙与安全软件（如 Windows 防火墙/Defender、360、火绒、企业 EDR 等，不限于单一厂商）：正常用户身份仍报拒绝访问、进程异常、超时或更新失败时，同时检查**防火墙出站拦截、主动防御、进程拦截与文件访问保护日志**，按需对 `grok.exe` 及 `.grok` 目录加白放行。
   - 排除前两层后再核登录态与账号额度。
