# 飞书信息收集 lark-collection

[English](README.md) · [技能入口](../SKILL.md)

把个人配置的飞书来源收进统一的本地 Markdown 收件箱，保存新增、变化、未处理信息和逐来源断点。资料、通知、讨论都能保留，明确行动再交现有 todo-collection，避免把所有收到的信息都造为待办。

## 一、准备与安装

使用 Python 3.9+ 标准库。真实飞书收取依赖既有 lark-cli 和相应领域技能。评论读取复用完整 lark-comment-review 包，认证沿 lark-auth-reuse 和平台已有登录处理，知识目录登记这两个内部依赖。独立复制本包时也准备它们，禁止只复制 SKILL.md。

从实际审阅检出或已发布固定版本选择 `skills/lark/lark-collection` 完整目录，以 `lark-collection` 为安装名。向现有 knowledge-install / skill-installer 指定实际完整包，先预览并保留定制。候选尚未发布时直接从交付检出试用，不猜 main 已有此包。

## 二、配置和第一次收件

复制[空白例](profile.example.json)到个人已有配置目录，填自己的用户 open ID、明确对象及范围，再启用来源，从 USER 或配置索引链接。例中来源默认关闭，占位符不能用于生产读取。账号、正文、认证及运行状态分别留在原本机位置。

从技能根运行，替换示例路径：

```text
python -B scripts/collect_inbox.py --profile /path/to/profile.json --snapshot /path/to/inbox.json --report /path/to/inbox.md --work-dir /path/to/intake-work
```

脚本核当前用户后只读启用来源。`comments`、`im`、`document` 是原生只读入口。表格、日历、会议、邮件和审批通过已有领域技能取得批次，再以 `--batches /path/to/batches.json` 接入。类型和字段见[来源读取](source-readers.md)；统一格式支持不表示所有对象都已自动读取或实测。

导入格式和待办边界见[批次输入与待办交接](batches.md)。已取得的批次也可运行：

```text
python -B scripts/inbox.py ingest --profile /path/to/profile.json --batch /path/to/batches.json --snapshot /path/to/inbox.json --report /path/to/inbox.md
```

## 三、阅读和处理

打开 inbox.md 看新收、变化、未处理和失败来源，后续复用 inbox.json 与同组输出路径。相同输入再次收取应零新增，编辑和新回复仍可成为变化。缺页或失败保留原成功信息，不能把缺口报成没有新内容。

标记只影响本地，将快照的完整稳定 `id` 作为一个参数：

```text
python -B scripts/inbox.py mark --snapshot /path/to/inbox.json --report /path/to/inbox.md --ids '<item-id>' --status read
```

`unread`、`archived` 同理。飞书已读、评论解决和业务完成分别维护。需行动先读原文及回复，按 todo-collection 已有合同判读责任、时间和后续决定，携原来源核重；普通通知留收件箱。转对话或派工作另核授权和实际接收。

## 四、验证与运行

技能根运行 `python -B -m unittest discover -s tests -v`。本地测试覆盖归并、适配、重复变化、范围隔离和保存失败；真实访问、语义提取、宿主调用、定时自然唤醒及业务写入按实际回执报告。

收件只读飞书并写本地结果。周期收取沿 automation-install 确认时间、承载和目标后部署；本包不自行创建调度或开放资源。

## 五、从旧安装接续

原安装ID `lark-inbox` 通过Knowledge更新目录的改名映射迁到 `lark-collection`，仅保留一个正式包。先预览并保留本地定制，沿原profile/snapshot/report及其断点继续，不重建空状态。持久schema `lark-inbox-profile/v1`、`lark-inbox-state/v1` 与现有脚本名保持兼容；名称改变不改变已读/归档状态、来源scope或opaque游标，也不授权改业务或定时。

首次配置先看[配置与接续](onboarding.md)：先自查、建议最小范围，只问关键缺项；既有配置复用。

可选[定向路由工作流](routing.md)及[关闭的例子](routing.example.json)只提供本地计划和回执账，仍需确认原生发送／回读入口与来源到目标授权；未知不自动重发。

只接新评论时可选`route.created_at_or_after`，填用户确认的含边界、带时区ISO创建时间起点。旧评论后改不算新；字段存在但空／非法阻止该路由，记录缺创建时间留gap。省略保留原行为，关闭示例空起点须确认后填，仅匹配明确配置的选择器。

可配`text_markers: ["@AI", "@agent"]`直接匹配文字，忽略大小写并支持全角＠，无需机器人；排除email、@aider和@agentic。旧mention_id兼容，两者配置时取任一命中。命中只是收件候选，原创建起点、授权、目标和未知回执门禁保持。

profile可选`attention_markers: ["@AI", "@agent"]`，没配路由或目标也会在报告原条旁标明文字命中；共用路由匹配规则，忽略大小写、支持全角＠并排除email与长词误命中。快照保留报告配置供mark重绘，ID、范围、游标与阅读状态不变；提示不创建投递或授权执行。旧profile省略字段保持原行为。
