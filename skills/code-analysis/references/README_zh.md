# 代码分析 code-analysis

分析整个仓库或子系统时，调用 `$code-analysis`，交付同一源码版本的《代码架构分析》和《代码结构分析》两份独立 Markdown。架构稿解释系统职责、边界和流程；结构稿定位实际目录、文件、入口及依赖。两稿互链，共用证据，分别回读。用户明确限定一个机制或结论时可直接回答，不强制生成两稿。

安装完整 `skills/code-analysis/`，包括元数据、references和scripts，Python AST脚本需要Python 3.9+。详见[技能入口](../SKILL.md)与[结构分析方法](structure-analysis.md)。

旧调用 `$code-architecture-analysis` 作为过渡入口保留，转交同层的 `code-analysis`。继续使用旧调用时须将两个完整目录一起安装，不能只安装兼容入口，也不另维护一份分析流程。既有旧包未升级时仍是原行为，不自动获得双稿交付。先核对安装来源及个人定制，备份有效修改后更新；消费者确认新入口可用前不删除旧目录。历史记录保留当时名称。
