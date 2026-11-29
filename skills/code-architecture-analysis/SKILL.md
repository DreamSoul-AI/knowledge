---
name: code-architecture-analysis
description: code-analysis 的旧调用兼容入口。用于接续明确使用旧标识的代码分析请求，分析方法和交付统一由 code-analysis 维护。
---

# 代码分析旧入口 code-architecture-analysis

这是 `$code-analysis` 的过渡调用名，不再维护独立分析流程。收到旧调用时，读取同层[code-analysis](../code-analysis/SKILL.md)，沿本次要求执行同一流程：完整分析交付架构分析和结构分析两份Markdown，明确限定的单问题可直接回答。

新包及所需引用和脚本须完整安装在同一技能根目录。找不到新包时说明缺少 `code-analysis`，沿[迁移说明](../code-analysis/references/README_zh.md)接续完整安装，不能把仅有兼容入口说成可用。不要自动改变用户已限定的分析范围，不因更名自行重跑旧项目。

旧脚本路径暂留用于既有直接调用。消费者和完整安装确认前不删除此入口；历史记录仍保留旧名称。
