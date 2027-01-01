# 加快交付 speedup

[English](README.md) | 中文

用于用户要求加快完成或执行流程出现无收益重复时。给出当前目标、已有产物与有效证据、实际变更和授权边界，调用`$speedup`选择最短可信验收并推进完整交付。它可独立使用，不依赖lifelong，也不调整模型、预算、权限或调度。

## 安装与使用

采用仓库现有安装流程，安装完整`skills/agent/execution/speedup`包。正式发布后可用宿主skill-installer：`install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/agent/execution/speedup`；未发布候选只从已审检出预览安装，不假定main已有包。保留原定制及恢复依据，安装不等于宿主已发现。

典型请求：“用speedup收尾这次文案改动，复用同版依据，只检查差异和引用。”涉及旧库迁接、外部写入或结果未知时保留真实验收与对账，不能因快而跳过。见[主指令](../SKILL.md)的正常例与反例。本文未提供量化提速实测。
