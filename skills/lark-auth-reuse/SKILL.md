---
name: lark-auth-reuse
description: 检查不同对话调用 lark-cli 时能否复用已有飞书授权，诊断 missing、运行身份或配置差异，并接续已授权的调用。适用于跨对话重复扫码、同机授权不可见及授权复用排查；登录和补权限沿现有 lark-shared 处理。
---

# 飞书授权复用 lark-auth-reuse

优先复用本机已有飞书授权，先定位不可用原因，避免让用户反复扫码。

## 1. 检查当前授权

先确认本机已安装 `lark-cli` 并可读 `lark-shared` 技能，执行只读身份校验：

```powershell
lark-cli auth status --json --verify
lark-cli whoami --as user
```

- 身份有效且 token 正常时，直接复用现有登录，代表用户访问资源显式加 `--as user`，继续原任务。

## 2. 报 `missing` 或鉴权失败时的三层排查

1. **先查执行身份与沙箱**：核对 `whoami`、实际进程身份与运行环境（如 Windows 离线沙箱读不到宿主用户凭据）。若宿主正常用户已有凭据，按正常审批申请退出沙箱执行并复验，不复制凭据或打印密钥。详见 [诊断与验证边界](references/README_zh.md)。
2. **再查网络与安全软件**：正常宿主身份下仍连接失败时，核查系统及第三方防火墙/安全软件拦截日志。
3. **最后区分权限缺口与登录过期**：用户身份有效但单份文档被拒属于资源权限或应用 scope 问题，不要靠反复扫码解决；仅在确需新增同意或登录已失效时，调用 `lark-shared` 展示登录链接/二维码，待用户完成后直接接续原任务（写操作结果不明先回读防重复写入）。

使用说明与参考：[中文](references/README_zh.md) / [English](references/README.md)。
