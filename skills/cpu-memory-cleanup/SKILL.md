---
name: cpu-memory-cleanup
description: 在 Windows 上初始化 CPU 内存清理工具、读取真实内存和进程，并按用户指定范围执行一次工作集整理或回看结果。用户说内存清理、内存压缩或使用此工具时适用；当前能力是工作集整理，不提供 CPU 调度、压缩算法或远程主机控制。
---

# CPU 内存清理 cpu-memory-cleanup

用已发布的 Rust CLI 整理同机 Windows x64 的工作集，或查看实际内存和进程。
只读查看、准备运行时和实际整理分别按本次要求执行。

## 找到可用的运行时

- 显式提供的版本目录或可信 EXE 优先。核安装回执、文件 SHA-256 和实际
  `--tool-info` 的版本、构建。默认用户目录缺文件时先区分权限及沙箱重定向。
- 需要准备运行时才用官方初始化脚本，默认取最新稳定 Release。同一任务
  沿用一个已核版本；复现时固定版本。脚本受限时保留原错误，遵守原执行策略。
- 仅在确认正式 EXE 缺失且获准准备时，用官方 `-RepairMissing` 恢复同一版本。
  拒绝启动或摘要不匹配时保留现场。初始化、离线准备及版本切换见
  [运行时操作](references/runtime-operations.md#初始化与恢复)。

## 先核范围和当前状态

- 从实际 EXE 的 `--tool-info` 核对工具、参数和权限。查看内存用
  `memory_status`，找目标用 `memory_targets`。
- 能执行时只整理用户指定的范围一次。范围影响其他应用且不明确时先问清。
  单进程和批次只用本次发现的身份，不猜 PID，也不把失败回退成全局整理。
- 整理前确认没有其他在途维护或已启用的规则。网页、应用按钮和其他
  Agent 共用这个限制。已有本机会话可按
  [整理前核对](references/runtime-operations.md#整理前核对) 查忙闲；发现冲突
  先停止本次派发。CLI 只保证实例内互斥。

## 按原样返回结果

- 普通整理先确认 `result_persistence.default=stdout_only`，
  且 `no_record_option=--no-record`，然后带 `--no-record` 执行。
  旧版缺这项能力时停止整理，可按实际能力继续只读查看。
- 正常调用直接解析 stdout 的 JSON，在对话报告。普通调用 `output_dir` 为 null，
  Run ID 不是历史路径。用户明确指定保存时才用其 `--output-dir`，去掉
  `--no-record`。只有已保存的结果能用 `memory_result` 回看。
- 退出码为 1 时仍解析完整 JSON，辨认已成功、失败或跳过的项。部分失败
  不扩大范围或自动重试。状态码、命令和批次格式见
  [工具调用](references/runtime-operations.md#工具调用)。
- 报告实际版本、构建、范围、前后可用量净差和目标工作集变化。工作集下降
  表示驻留减少，访问时可以重新驻留；工具不删除数据或保证 CPU 提速。

## 安装范围

Knowledge 包只含技能文档。运行时由官方产品仓库维护并独立更新。
同机 Agent 需要相应文件及命令权限。普通使用不改项目文件或 Git，
也不创建定时规则。明确开展产品维护或指定归档时按该项范围处理。

[中文安装和更新](references/README_zh.md) · [English guide](references/README.md)
