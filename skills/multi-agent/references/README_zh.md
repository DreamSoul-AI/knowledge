# 多 Agent 协作 multi-agent

[English](README.md) | **中文**

按任务依赖组织多个 Agent 分工、验收与接续，支持主调度、共享任务记录的子代理 Swarm 及执行/监理持续协作。

## 适用场景

- 任务需要拆分为多个独立子任务并行推进
- 需要约定每份产物的唯一写入方、交接版本和独立验收人

## 派工与复验

先读[技能主指令](../SKILL.md)。独立分支由主调度统一验收。双方共同实施时，按[交叉验收](continuous.md#交叉验收4-步闭环)各交一份实物，从原始材料复验对方的工作。退回时给出版本、反例和预期结果。原作者修正后交原复核人，双方确认同一版整体通过再收束。

使用原生 Goals 时，子代理可建议修改目标。首次设定、成果或标准实质改变、切换里程碑时，由主对话[按需更新目标](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/goal-setting/references/native-goals.md)，回读原对话、正文和 `active` 状态后再按新目标派工。原范围内返工沿用原目标、负责人和工作键。

与 [lifelong](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/lifelong/references/README_zh.md) 配合时，保留固定原生子代理 ID。已有产物先验收，在途用 `wait_agent` 等待。仅当原搭档空闲且本次动作尚未投递时，才用 `followup_task` 续派。`send_message` 只传递消息。实际开工和交付需另核。

在 Codex 中调用 `spawn_agent` 时必须显式传 `fork_turns: "none"`（省略时宿主默认取 `"all"` 复制整段父历史，长会话下会严重放大 Token 消耗），并按职责命名子代理（如 `executor`、`verifier`），先查 `list_agents` 再用 `followup_task` 复用同职责空闲角色，禁止按一次性微任务反复新建子代理。

## 可选安装

离线复核直接使用本地文件。另需从仓库安装时，可在 Codex 中发送以下指令。仓库版本可能与手头的副本不同。

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/multi-agent 的完整技能包。
```

## 参考文档

- [协作架构与选型](architectures.md)
- [持续执行与监理协作](continuous.md)
- [协作实验协议](experiment-protocol.md)

单独阅读本技能时，可从 [goal-setting](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/goal-setting) 和 [lifelong](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/lifelong) 的正式入口打开按需使用的配套参考。
