# 定时 GitHub 汇总 scheduled-github-summary

[English](README.md) | 中文

复用 [github-summary](../../skills/github-summary/SKILL.md) 盘点已配置仓库、分支和 Issues 收件入口，汇总提交、PR／CI、Actions 用量及可核实计费，再将经验候选移交 [learn](../../skills/learn/SKILL.md) 或已有每日经验整理。每轮随后调用 [github-maintenance](../../skills/github-maintenance/SKILL.md)，按既有授权实施修复与收尾，并将结果写回同一轮报告。明确只读时交维护预览。

建议每日，可参考业务时区 08:30；周期、时刻、时区、接收方和读写授权均由使用者配置。示例默认停用，不含个人目标、凭据或路径。默认只读来源并在明确的本地位置保存报告，不改远端、删分支、关 Issue 或启停 workflow。

采用[提示词](prompt.md)及[配置](config.example.yaml)，准备完整已采用技能与外部项目规则。Codex 默认本机 Heartbeat 接续指定对话，实际安装沿 [automation-install](../../skills/automation-install/SKILL.md) 和[部署说明](../README_zh.md#codex-部署)办理；本目录不直接注册任务。

按计划时刻固定截止，逐来源接续成功覆盖和未完项，保留 Issues 原文与内容版本。已有 scheduled-learning 时配置唯一经验写入方，本任务交接证据与接收回执，不重复归并同题。首次无基线只建现状；权限、分页、评论或计费缺口如实保留，不假称全覆盖。

首次或配置变更后按明确窗口立即手动预演，用固定材料或已授权只读来源核对报告、Issues 类型区分、重复运行及交接；手动预演不改生产游标。自然定时触发、实时费用和真实接收写入分别验收，不以定义已发布代替部署已运行。
