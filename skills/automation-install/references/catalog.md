# 可安装的定时任务

先读 [Knowledge 定时任务总表](https://github.com/DreamSoul-AI/knowledge/tree/main/automations)。逐项确认共用定义是否可用。新增定义时登记在该目录，安装器沿目录发现。

| 任务 | 入口 | 开始前核对 |
| --- | --- | --- |
| 定时会议总结 | [scheduled-meeting-summary](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-meeting-summary) | 会议来源、归档路径及已有汇总覆盖。发布留言或同步云端按使用者配置 |
| 定时电子邮件总结 | [scheduled-email-summary](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-email-summary) | 邮箱、范围、摘要输出位置 |
| 定时工作区同步 | [scheduled-workspace-sync](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-workspace-sync) | 工作区、基础模板、已采用技能。组织分发、私有 Git 和云端写入分别检查 |
| 定时 GitHub 汇总 | [scheduled-github-summary](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-github-summary) | 建议每日，可参考本人所配时区 08:30。核对仓库／分支、Issues 收件入口、截止和经验唯一写入方；默认只读来源 |
| 定时对话维护 | [scheduled-conversation-maintenance](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-conversation-maintenance) | 已安装的 conversation-maintenance、已选对话范围和本机回执位置；默认仅检查 |
| 定时经验整理 | [scheduled-learning](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-learning) | 可读来源、经验归属、接收位置和收件权限 |
| 定时词库维护 | `scheduled-lexicon` 或已采用的 `lexicon` | 推荐每日，参考 08:15。AGENTS.md 指出项目 `词库.md`，按需找 REPO.md、USER.md |
| 定时工作总结 | `scheduled-work-summary` 或已采用的 `work-summary` | 推荐每周，参考周六 00:00；需要日报时选每日。逐项核对报告窗口和草稿目标 |
| 定时会议背景 | `scheduled-meeting-background` 或已采用的 `meeting-background` | 推荐会前，周例会参考周一 08:00。不同会议系列各配本人章节、历史版式和草稿目标 |

参考时刻采用 Asia/Shanghai。实际时区、周期和时段由使用者选择。尚无共用定义时，沿已采用技能和本地项目规则准备同范围的执行提示。

词库维护独立启用时，经验整理用 `vocabulary.mode: external`，转交候选或引用已读回的结果。先核对所选定义，避免两条任务维护同一份词库。每周会议背景是会前的个人草稿，定时会议总结整理已结束会议。核对各自实际产物再决定是否并存。

公司面板、外部 Agent 协作、办公室巡检和其他可用任务也可选装。只有目标使用者具备对应任务定义或可用 Skill、实际权限、宿主和目标位置时才生成计划。自己的定时区可作为已有任务证据。通用包仅保存可复用的说明。
