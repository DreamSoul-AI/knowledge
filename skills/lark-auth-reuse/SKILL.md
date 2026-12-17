---
name: lark-auth-reuse
description: 调用 lark-cli 遇到 token_missing、missing、未登录、unauthorized、_notice 登录提示，或准备运行 lark-cli auth login / 让用户重新扫码前必须优先触发本技能。核对当前进程真实身份（Windows HKCU/DPAPI 与沙箱差异）、profile 配置及同机已有飞书授权能否直接复用，避免跨对话重复扫码；仅确认非运行身份隔离且确需新增授权时再转交 lark-shared。
---

# 飞书授权复用 lark-auth-reuse

调用 `lark-cli` 报未登录 / `token_missing` 或准备向用户索要扫码前，**先跑本技能定位能否直接复用本机已有授权**，避免因切换对话或沙箱身份差异让用户反复扫码。

## 1. 核对当前身份与 Token 状态

确认环境已有 `lark-cli` 并可读 `lark-shared` 技能后，先做只读校验：

```powershell
lark-cli auth status --json --verify
lark-cli whoami --as user
```

- 服务端验证通过且用户 token 有效时，直接复用现有登录；后续代表用户访问业务资源显式加 `--as user` 并继续原任务。
- 注意：`identity=user` 但 token 为 `missing` 仍属当前进程不可用，按下节排查。

## 2. 报 `missing` 时先核进程真实身份与配置

`lark-cli` 用户凭据按「应用 + 用户」存储（不按对话 ID 隔离），在 Windows 上依赖当前进程用户的 **HKCU 注册表与 DPAPI**（见 `keychain_windows.go` / `token_store.go`）。**环境变量 `$env:USERNAME` 相同不代表进程真实 Windows 身份相同**（例如 `CodexSandboxOffline` 等受限沙箱进程读不到宿主用户的 DPAPI 凭据）。先采集非敏感诊断信息（严禁打印完整配置、`appSecret` 或 token）：

```powershell
[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
lark-cli --version
$larkReuseConfig = lark-cli config show | ConvertFrom-Json
$larkReuseConfig | Select-Object profile,profileSource,workspace,brand,appId
```

- **若进程身份处于受限沙箱**，而宿主正常用户已有有效凭据：沿宿主工具的正常审批流程申请在凭据可用的正常用户环境下执行本次必要命令（说明具体读写影响），获准后复验身份并只接续尚未成功的操作（写操作结果不明先回读防重），不复制注册表/令牌，也不静默切换为 bot。
- **若正常宿主身份仍网络异常**：顺手核查系统及第三方防火墙/安全软件拦截记录。

## 3. 分清配置差异、Scope 缺口与文档资源权限

| 观察到的现象 | 实际原因与处理方式 |
| --- | --- |
| `appId` 或 `profile` 与项目约定不同 | 切回当前项目采用的配置/profile 后重验，不要新扫码 |
| 正常宿主用户且同 profile 仍 `missing` 或刷新失败 | 登录确实缺失或过期，转 `lark-shared` 重新登录 |
| 用户身份有效，报错缺少接口 scope | 应用后台权限或用户同意 scope 不足，按需走 `lark-shared` 增量补授权（不默认申全量权限） |
| 用户身份有效，单份文档/目录报拒绝访问 | 目标文档的资源共享权限不足，请有权限方开通文档权限（重新扫码无法解决） |

使用说明与源码机制参考：[中文](references/README_zh.md) / [English](references/README.md)。
