# CPU 内存清理运行时操作

## 初始化与恢复

Knowledge 包不带程序或测试脚本。使用[产品仓库](https://github.com/DreamSoul-AI/cpu-memory-cleanup)维护的
`scripts/agent-skill/install-runtime.ps1` 及其依赖 `release.ps1`。开发验证用的
`test-runtime.ps1` 不属于普通安装。日常使用不需要源码、Git、项目文档、
Python、Node、Rust、MCP、管理员安装或桌面窗口。

默认从当前用户的 `%LOCALAPPDATA%/DreamSoul/CPU Memory Cleanup/agent-runtime/setup/`
复用已核的初始化副本。首次需要时可从[官方初始化代码](https://github.com/DreamSoul-AI/cpu-memory-cleanup/tree/main/scripts/agent-skill)
或正式发布附件取得两个文件，记录来源版本或源码 commit，放在用户目录。
使用 `install-runtime.ps1` 选择[稳定版发布](https://github.com/DreamSoul-AI/cpu-memory-cleanup/releases/latest)
并验附件 SHA-256。初始化只查静态工具目录，安装 Skill 本身不执行脚本。

```powershell
$setup = Join-Path $env:LOCALAPPDATA 'DreamSoul/CPU Memory Cleanup/agent-runtime/setup/install-runtime.ps1'
$runtime = & $setup | ConvertFrom-Json
$exe = $runtime.executable
```

每个 tag 和附件摘要对应一个目录，各版本可以并存。初始化保存实际版本、
构建、来源和逐文件摘要。传 `-Version` 可指定复现版本；已保存的官方
Release JSON 加同版 ZIP 可离线准备，详见[安装说明](README_zh.md#更新指定版本与离线使用)。

- 使用宿主允许的 PowerShell。已有验证使用 PowerShell 7，5.1 运行未验证。
  保留执行策略和防护，避免 Bypass、内联重写或关闭安全功能。
- 已知安装目录应有 `install-receipt.json` 和 `cpu-memory-cleanup.exe`。
  查逐文件 SHA-256，再从绝对路径执行 `--tool-info`，核版本和构建。
- 文件看似缺失时保留实际 I/O 错误，区分不存在、权限及用户目录重定向。
  启动被拒时记阶段和原错误，例如 Windows 错误 5，并核对实际许可或拦截记录。
  摘要或版本不匹配时保留现场。
- 仅在已有准备运行时的授权且正式 EXE 确实缺失时，用官方 `-RepairMissing`
  恢复一次。`-RuntimeRoot` 指向版本目录的父目录，`-Version` 使用回执或已确认
  的正式版本。脚本要求已有文件通过校验。旧初始化脚本没有该参数时，从同一
  个已核官方提交取一对脚本。恢复后重新核对实际路径、版本和构建。
- 用户提供可信本地构建时也核 `--tool-info`、版本、构建和无记录能力，按
  本地来源报告。安装通过、版本读取或动画演示只证明对应步骤。

## 整理前核对

使用同任务已核过的绝对路径，从 `--tool-info` 读取当前参数和权限。
已有 localhost 会话时，通过 `api/session` 和带 `X-Session-Token` 的
`api/state` 检查 `busy` 和 `rule.armed`。发现另一项维护或已启用的
规则时不重复派发，保留用户已有任务。CLI 的互斥范围为实例内，
另一进程、网页按钮或其他 Agent 执行时仍需协调。

只准备、查看状态或定位进程时不执行整理。用户明确给了本次范围时，
按该范围整理一次。历史安装或测试请求不能开启定时或扩大授权。

## 工具调用

| 用户要做的事 | 当前参数，从实际版本确认 |
| --- | --- |
| 查看真实内存 | `--tool memory_status` |
| 列进程并发现目标身份 | `--tool memory_targets` |
| 整理用户明确要求的全局范围 | `--tool memory_cleanup --confirm --no-record` |
| 整理一个已确认的进程 | `--tool memory_process_cleanup --pid <PID> --created-at <本次发现的身份> --confirm --no-record` |
| 整理明确目标批次 | `--tool memory_batch_cleanup --request-file <UTF-8 JSON> --confirm --no-record` |
| 回读用户先前明确保存的结果 | `--tool memory_result --run-dir <返回的output_dir>` |

批次输入为 `{"targets":[<memory_targets返回的目标对象>],"protections":[]}`。
替换为本次发现的真实对象。单目标用原 PID 和 `created_at`。用参数调用程序，
不要把用户文字拼成 shell 代码，不按名称猜 PID 或换目标重试。

普通整理要求 `result_persistence.default` 为 `stdout_only`，`no_record_option`
为 `--no-record`。旧构建缺能力就停在只读，不删参数重试、改成保存目录，
或先保存再清理。普通操作不指定 `--output-dir`，不创建运行目录、report.json、
timing.json、Markdown 或额外回执，不重定向 stdout。安装回执用途另计。
用户明确要保存时按指定输出目录执行；已有历史保持原样。

从 UTF-8 stdout 读取完整 JSON。退出码 0 是完整成功，1 包括
`partial`、`failed`、`unknown`、`cancelled`，2 是参数或入口错误。
先确认哪些动作已经发生，再报告实际构建、前后快照和成功、失败、跳过
数量。普通调用的 `output_dir` 应为 null。仅有 Run ID 时不能回读历史。
用户所说的“内存压缩”在这里落实为工作集整理，报告时写清这个能力。
产品改变接口、支持平台或初始化方式时再同步说明，结果始终记录实际版本。
