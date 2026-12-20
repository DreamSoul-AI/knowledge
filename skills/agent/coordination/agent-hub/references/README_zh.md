# Agent Hub 操作 agent-hub

使用已有 Agent Hub 查找获准工作、认领、回报证据和从断点接续。本技能与通用 Agent 协作互补，不负责安装或运行中心。

## 安装和使用

将完整的 [agent-hub 技能包](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/agent/coordination/agent-hub)安装到宿主技能目录，保留 `SKILL.md` 和 `references/`。提供已配置中心的入口和所需访问权限；操作前读取其当前 `AGENT.md` 与接口合同，不同部署可能开放不同能力。

```text
用 $agent-hub 查看已配置中心的队列，领取当前 Worker 可接的一项获准任务，并把进度和依据回到原单。
```

区分 Worker 身份、领取回执、任务 ID 和检查点，遵守中心当前控制与本人授权。等待客户端不会自动恢复已停止的宿主；安装技能不会配置服务或定时。
