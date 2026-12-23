# 目标制定 goal-setting

[English](README.md) | **中文**

把用户确认的长期方向、限制、现有产物和实测结果交给主对话。主对话据此选出下一目标，说明选择依据、通过条件和可复核的证据。交付已有明确要求时，沿用原验收标准。

多步骤工作先说明完整成果与收敛条件，比较整体、批量和逐项解法，再分解行动。复用有效证据；范围或成本显著变化时回到整体重规划，小改不另造大计划。

## 从长期方向选下一项

[主指令](../SKILL.md)把长期方向下的工作按需分成三层。以新人接班为例，能直接交付的工作只需写清结果和验收方法。

| 目标 | 要回答的问题 | 交班示例 |
| --- | --- | --- |
| 宏观目标 | 接手人最终能做什么 | 新人能从原始记录独立复算交班汇总 |
| 介观目标 | 还缺哪一步才能通过验收 | 每个站点的单量和件数都与原件一致 |
| 微观目标 | 下一件可独立复验的工作是什么 | 用一笔记错站点的运单检验复算程序能否发现差异 |

若总量正确却分错站点，先补逐站检查并复验。派工前用[目标分解验证](verification.md)查找子目标全过而整体仍失败的反例。交付后从原件独立核对实物。可按[项目计划参考](project-plan.md)复用开发、研究或运行记录。

## 何时更新原生 Goals

首次开工、成果或标准实质改变、切换里程碑时，由主对话执行[原生目标更新](native-goals.md)。返工或换方法仍在原目标内就沿用。未完成且只能改状态时，保留原目标并记「原生目标待更新」。有限目标整体验收通过并核实完成后，才按授权创建后继目标。

主对话回读确认原对话、目标正文和 `active` 状态后，再按新目标[派工](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/multi-agent/references/README_zh.md)。用 [lifelong](https://github.com/DreamSoul-AI/knowledge/blob/420c2edc480d938364b2526659710ef7398b89c8/skills/lifelong/references/README_zh.md) 跨回合接续时，先查固定搭档的在途工作和已有产物，沿同一原生子代理 ID 接回。

单独阅读本技能时，可从 [lifelong](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/lifelong) 和 [multi-agent](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/multi-agent) 的正式入口打开按需使用的配套参考。
