# 评论采集与待办交接

`scripts/collect_comments.py` 接续已有评论采集原型，复用 `lark-cli` 的只读评论入口和本包分页校验器。准备好用户身份、获准的文档清单与本地结果目录后即可运行。使用 Python 3.9+ 标准库；飞书操作先读已有 lark-shared、lark-drive 的评论及回复说明。

## 明确范围后采集

把账号和完整分享链接放在使用者自己的范围文件中。可选 `since`、`until` 为含端点的 Unix 秒，按每条回复的真实 `update_time` 筛选。目录范围先由现有 lark-drive 在授权目录内完整分页枚举，核排除项、快捷方式与真实文档身份，再将获准对象写入同一 `documents` 清单；本程序不自行发现全盘资源。

```json
{
  "account_id": "<当前用户的 open_id>",
  "documents": [{"url": "https://example.feishu.cn/docx/<document-token>"}],
  "since": 1798156800,
  "until": 1798243199
}
```

示例值要换成本次实际范围；不需要时间窗时省略两项。先按共享身份规则核 `lark-cli whoami --as user`。程序执行真实模式时还会核对账号，不接受另一个账号的旧状态。Windows 若 Python 无法直接启动 npm 的 PowerShell shim，将 `LARK_CLI_BIN` 指向已核实的原生 CLI 可执行文件，保持 argv 调用，不拼接 shell 命令。

从完整技能包根运行：

```text
python -B -X utf8 scripts/collect_comments.py collect --scope approved-scope.json --live --state private-state.json --output collected
```

默认只读未解决评论。用户明确要求历史已解决串时加 `--include-resolved`。`--page-size` 可选 1–100，`--max-pages` 限制每层页数。所有外层评论页和每串独立回复页均读到终页；未知 `has_more`、缺少时间、跨对象页、循环游标、同 ID 冲突或读取失败都会留下缺口，不当作成功空源。外层根评论的创建时间不用于截断旧串，旧串新增回复或编辑仍能进入窗口。

## 结果与成功位置

`collected/results.json` 含筛选结果、命中串的完整 `thread_context`、逐文档覆盖及与上次成功快照的差分。每条保留服务端文档、评论、回复 ID、作者、结构化提及、原始内容元素、真实时间、解决状态、引用与 relation。状态文件另保留原始分页与完整文档快照，供恢复和复查。原始文本、账号及真实配置留在使用者获准的本地位置，不随技能分发。

只有整份文档及全部串读完才替换该文档成功快照；结果先保存，再接受状态。失败保留上次成功快照并标 `stale`，其他成功文档照常保存。无可用旧快照时明确缺源。完整分页仍是分时读取；如发现编辑冲突就重读，不能宣称服务端原子快照。

同一轮中断后，用相同账号、清单、时间窗和解决状态加 `--retry-failed`，只重读失败文档，已经成功的文档保留原读取时刻并标 `reused`。这是文档级续采，失败文档从第一页重读，避免拼接不同时刻的旧页。要刷新新增变化，正常重新 `collect`，不要把恢复旧轮当作刷新。单个状态文件由一个进程写入。

差分区分 `added`、`changed`（保留前后值）和 `not_returned`。后者只在相同解决状态筛选下比较，可能源于删除、解决状态改变、可见性变化等；逐串核实后才决定怎样交接。换筛选或看不到原评论，都不能自动完成、撤回、重开或重发。

已有旧原型的未绑定账号状态先保留原件；核实身份后用新状态文件读取，不靠手改账号强行延续。可在缓存上运行 `search --state private-state.json --since <秒> --until <秒> --output selected`，其他可选筛选有 `--text`、`--author`、`--mention`、`--unresolved`。搜索不刷新远端。

## 责任判断与 todo-collection

Agent 读取命中项及完整串上下文，按原话和后续纠正判断个人承诺、明确指派、他人自记、普通讨论、独立审核与实施。结构化 @ 保留真实对象；字面 TODO 或被提及只用于找线索。输出每项的责任依据、交付、已做部分、余项及原来源，非义务给排除依据。

把已审结果交 `todo-collection` 的 `references/message-coverage.md`，通过其 `scripts/prepare_sources.py` 接收 `document_comment` 通道。使用稳定原 ID、原始时间和可访问原链接，按原事项／义务去重；采集成功位置与已审对账位置分别保存。没有可用定位时标缺口，不生成自造评论分享地址。`not_returned` 的项在核清撤回依据前保留对账缺口。该交接依赖 Agent 语义判读，采集器不自动提取责任，也不写日志、任务中心或评论。

## 验证

在包根运行 `python -B -X utf8 -m unittest discover -s tests -v`。用已有真实缓存或一份获准文档核采集入口，分别报告离线分页／失败回归、真实只读采集、人工责任判读与后续对账结果。平台写入及定时部署沿各自授权；本包不配置调度。
