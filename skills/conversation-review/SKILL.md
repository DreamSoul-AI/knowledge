---
name: conversation-review
description: 回看指定对话或用户提供的聊天记录，梳理目标、方案变化、决定、纠正和未完事项，默认在对话回答。支持Markdown等可读记录，以及Codex和Antigravity的已验证公开JSONL记录适配。
---

# 对话回顾 conversation-review

基于可取得的公开记录，讲清楚这段讨论在解决什么、中间为什么改方向、最后定了什么、还留下什么待办。

## 1. 定位与读取来源

- **普通文本 / Markdown 记录**：直接阅读，按行号或章节定位决定，见 [普通记录阅读](references/markdown-source.md)。
- **Codex 对话**：通过对话工具或随包 `scripts/review.py` 按唯一会话 ID 读取目标范围的完整公开发言与关键工具结果（详见 [读取说明](references/README_zh.md) 和 [记录边界](references/record-format.md)）。
- **Antigravity 原生日志**：显式使用 `--source-format antigravity`，按 [Antigravity 来源适配](references/antigravity-source.md) 只提取公开请求、回复与工具调用（排除隐藏推理与凭据）。
- 读取不完整时直接说明缺口，交付已有依据的部分。

## 2. 提炼演进与结论

按事项主线整理（避免逐条流水账），串起**最初目标 → 方案与反馈 → 关键转折/用户纠正 → 当前有效决定 → 未完事项**。较复杂回顾参考 [回顾组织](references/review-standard.md)。

- 区分「用户已确认」「Agent 建议」和「实际产物/测试结果」，后续纠正覆盖旧决定时明确标出改动点。
- 关键决定或争议点附消息时间、回合或原记录位置，不编造缺失原因或链接。

## 3. 回复与交接

- 默认直接在当前对话回答：先给总体结论，再展开关键转折、现行决定、未完事项和成果入口。
- 涉及确认暂停或继续恢复任务时，按需转交 [conversation-resume](https://github.com/DreamSoul-AI/knowledge/blob/e22c3c42192e57edec429138a44a2390c5e1c8df/skills/conversation-resume/SKILL.md)；需要保真归档时供 `conversation-archive` 调用；跨对话工作盘点交给 `work-summary`。
