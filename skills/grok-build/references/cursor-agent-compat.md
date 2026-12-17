# Cursor Agent CLI 兼容调用与 Windows 回执

官方正将旧 `cursor-agent` 与旧 `grok`（1.x）合并为统一版 **Grok Build CLI 2.x**。本参考保留原 `cursor` 技能中经实测验证的 `cursor-agent` / `cursor-agent.cmd` 过渡期调用、Windows 启动器坑位与纯 Worker 交接做法。

## 确认入口与 Windows 启动器

用 `Get-Command cursor-agent,agent,cursor -All -ErrorAction SilentlyContinue` 定位真实入口，再核对 `--help`。本机 `cursor.cmd --help` 显示编辑器选项和 `agent` 子命令，`cursor-agent` 的帮助直接列出 `--print`、`--mode` 和 `--output-format`。需要身份诊断时用 `cursor-agent.cmd whoami` 或 `cursor-agent.cmd status`，保留已登录环境，不复制令牌。

在 Windows PowerShell 5.1 默认执行策略下，直接运行 `cursor-agent` 可能命中 `cursor-agent.ps1` 并被策略拦截；此时直接调用 **`cursor-agent.cmd`** 或指定版本目录的 `node.exe` + `index.js` 即可，无需修改系统执行策略。

**重要限制**：Windows `.cmd` 批处理会在第一个换行符处截断多行命令行参数。因此通过 `cursor-agent.cmd` 传参时**必须只传单行提示词**；完整多行任务说明先写入共享交接文件（如 `.tmp/cursor-handoff/collab-sync.md`），再在单行提示词里指向该文件，或直接调用版本目录的 `node.exe` + `index.js`。

## Headless 调用、回执校验与纯 Worker 交接

1. 审阅与问答用 `--workspace <目录> --mode ask --print --output-format json <单行提示词>`；需要修改隔离副本且已获授权时，使用单独工作树并按需传 `--trust` / `-f`（仅对已确认可信的隔离目录传 `--trust`）。接续原会话时在原工作目录传 `--resume <session_id>`。
2. 成功回执须满足退出码为 `0`，JSON 中 `type` 为 `result`、`subtype` 为 `success`、`is_error` 为 `false`，且有非空 `result`。`--output-format json` 的 `result` 字段可能把简短前置说明与最终输出拼在一起，需要严格单行校验或查看工具事件时改用 `--output-format stream-json`。
3. **纯 Worker 文件兜底交接**：将 `--workspace` 限定到隔离任务目录，要求把成果落盘到指定文件，并在固定交接文件末尾**只追加不覆盖**写入带北京时间、方向、任务 ID、`session_id` 和产物路径的回执，由当前宿主结合源文件、差异与测试独立复核。

## 版本迁移、回退与三层连通排障

- **迁移到统一版 Grok Build CLI 2.x**：`cursor-agent.cmd update --channel grok`（将 `agent`、`grok`、`cursor-agent` 统一迁至 Grok CLI，升级后用 `grok --version` 核对 `2.x` 并复跑最小只读烟测）。
- **保持原渠道更新或回退**：原渠道小版本更新用 `cursor-agent.cmd update`；从 2.x 回退用 `cursor-agent.cmd update --channel cursor`。不建议配静默自动更新。
- **Windows 连通与未登录三层排障**：
  1. 先查 `whoami`：若在 `CodexSandboxOffline` 等离线受限沙箱内，读不到宿主用户登录态且断网，会误报 `unauthenticated`；若自动审批因「工作区额度不足」拒掉提权请求，直接提示用户改宿主权限/审批开关。
  2. 再查宿主防火墙与安全软件（如 Windows 防火墙/Defender、360、火绒、企业 EDR 等，不限于单一厂商）：正常宿主身份下仍报拒绝访问、进程异常、网络失败或更新受阻时，同时检查**防火墙出站拦截、主动防御、进程拦截与文件访问保护日志**，按需对 `cursor-agent.cmd` / 对应版本目录的 `node.exe` 加白放行。
  3. 排除上述两层后再用 `cursor-agent.cmd whoami` 或 `status` 判断是否需要重新登录。

## 合成样本验证参考

2026 年 12 月 13 日从 Antigravity 桌面端实测 `cursor-agent.cmd`（`2026.12.10-878bda3`）在隔离目录执行 `--trust --mode ask --print --output-format json` 退出码 `0`、`type=result`/`subtype=success`/`is_error=false`、成功读回随机标记且源文件 SHA-256 与目录清单未变。实测该 Windows 版本拒绝 `--sandbox enabled`，不能将目录变量或 Ask 模式当成文件系统隔离。

```powershell
$probeWorkspace = (New-Item -ItemType Directory -Path (Join-Path $probeRoot 'workspace') -ErrorAction Stop).FullName
$fixture = Join-Path $probeWorkspace 'fixture.txt'
$marker = 'CURSOR-READ-' + [guid]::NewGuid().ToString('N')
Set-Content -LiteralPath $fixture -Value $marker -Encoding utf8NoBOM
$hashBefore = (Get-FileHash -LiteralPath $fixture).Hash

$promptText = 'Use the workspace file-reading tool to read only fixture.txt. Return the single line exactly, without quotes or Markdown. Do not use shell, edit files, or call MCP or external tools.'
& (Join-Path $runtimeDir 'node.exe') (Join-Path $runtimeDir 'index.js') --workspace $probeWorkspace --trust --mode ask --print --output-format json $promptText 1> $stdoutFile 2> $stderrFile
```

官方参考：[Cursor CLI 参数](https://cursor.com/docs/cli/reference/parameters) · [Cursor CLI 输出格式](https://cursor.com/docs/cli/reference/output-format)
