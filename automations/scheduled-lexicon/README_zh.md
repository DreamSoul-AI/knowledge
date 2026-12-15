# 定时词库维护 scheduled-lexicon

[English](README.md) | 简体中文

调用词库技能，按项目、仓库和个人入口增量维护 `词库.md`。部署要能读取 AGENTS.md 中的词库入口。和定时经验整理一起装时，在经验整理配置选 `vocabulary.mode: external`，由本任务统一写同一份词库。

推荐每日一次。可选每周或其他固定时段。

填写实际项目的[配置](config.example.yaml)，使用[提示词](prompt.md)执行。启用和调整调度走宿主原生工具；Codex 默认使用本机 Heartbeat。安装时立即按固定业务时刻用只读或隔离输出试跑，保留回执。核对新词、普通输入和重复运行。项目专用样本写对应项目，重复样本零写，个人词库不受同仓项目改动影响。

关联技能 [lexicon](../../skills/lexicon/SKILL.md)。
