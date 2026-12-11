# Antigravity 公开记录来源适配

此适配读取使用者明确指定的 `brain/<会话ID>/.system_generated/logs/transcript.jsonl`，可配同目录 `transcript_full.jsonl`，供 review 与 archive 共用。当前依据是一次实际可读导出的字段、类型和行级身份核对；不是所有 Antigravity 版本或云端会话的通用导出接口。不搜索其他对话正文，不把源文件整份复制进归档。

## 读取和截止

两项 CLI 默认仍为 Codex。Antigravity 必须显式选 `--source-format antigravity`、指定准确 `--source` 与 `--session`。`--full-source` 可省略，此时只检查短文件同目录的固定文件名；没有全量文件时，只能处理无需恢复的公开字段，有公开截断就报错，不猜补。

```text
python skills/conversation-review/scripts/review.py --source-format antigravity --source <brain/ID/.system_generated/logs/transcript.jsonl> --full-source <同目录/transcript_full.jsonl> --session <ID> --through-id <step_index> --view records
python skills/conversation-archive/scripts/archive.py --source-format antigravity --source <brain/ID/.system_generated/logs/transcript.jsonl> --full-source <同目录/transcript_full.jsonl> --session <ID> --through-id <step_index> --title <事项名称> --output <隔离归档目录> --review-skill <完整conversation-review目录>
```

使用实际完整安装路径调用；省略 `--review-skill` 时 archive 找同一技能根下的 review。`--through-id` 使用非负整数 `step_index`，不是 Codex 消息ID。截止包含该步中全部已完成公开子项，不读后续步；同一步多个用户请求或工具调用的内部稳定ID由步号及槽位派生，明确标记 `id_origin`，不冒充平台原生消息/调用ID。review 返回的 `through_id` 和 timing 的截止点是原步号，archive 验证另存 `source_cutoff_step`。

## 身份、恢复与公开边界

- 实际路径须指向所选会话的 `.system_generated/logs`，完整文件必须与短文件同目录。源身份依赖明确提供的会话目录及唯一的 `step_index/created_at/type/source/status` 对账，不是平台签名或防伪证明。重复、乱序、不同目录/会话、缺匹配行及冲突元数据停止处理。
- 截止限制公开输出，不是按字节读取优化；匹配前会核完整伴随文件中已完成行的步号唯一性，避免同一截止步的后续重复行被当成唯一原件。只读本次指定的一对文件，不扩展其他对话。
- 仅按 `truncated_fields` 中明确标记的 `content`、`tool_calls` 从唯一匹配完整行恢复。完整行仍截断、字段缺失或未截断的公开内容冲突时失败。完整文件的未截断参数可以与短文件JSON序列化字符串比较，但不因此将未标记字段替换成另一种类型；没有完整文件时也不声称取得原参数类型。
- `USER_INPUT/USER_EXPLICIT` 只拆明确的 `<USER_REQUEST>` 包装，逐段保留内部原文、顺序、空格和换行。外层已观察的 `ADDITIONAL_METADATA`、`USER_SETTINGS_CHANGE` 不当用户发言；未知、嵌套歧义或未识别的外部正文报错，不能为了成稿静默删除。
- `PLANNER_RESPONSE/MODEL` 的公开 `content` 用现有 `kind=commentary` 并标 `native_phase=unclassified`，源没有区分正式终态与进度，不能声称全部是正式回复。时间取 `created_at`，无原生轮次耗时就不推算。展示层应据该标记区别旧 Codex commentary；解析候选不改 renderer。
- 明确工具调用读取 `tool_calls[].name` 和 `args`，不误用 `arguments`。已确定的调用保存到工具记录，未提供的调用ID保持未知。`GENERIC/MODEL` 虽在观察中紧随工具调用，仍缺公开性与逐条返回配对依据，当前全部排除并给缺口；不伪装成正式回复或已完整归档的工具结果。
- thinking/reasoning 隐藏字段与系统上下文不进入正文、工具记录或日志。结构化工具参数中的同名隐藏字段也排除，不将完整源文件落盘。原文中使用者自己写的普通文字不做语义改写。图片等非文字只标类型和缺口，不复制媒体URI或声称已取得原件。
- 未换行尾行留待下次，未完成公开步及之后记录不发布；明确请求的截止点没到达就报错。已归档公开历史改变、消失、乱序或已有产物被手工修改，由原 archive 增量保护拒绝覆盖。排除的上下文不是已读保真范围，公开投影的哈希不能用来核对隐藏原文。

当前已读保真范围是公开用户请求、阶段未标记的公开回复与已确定工具调用，GENERIC结果未正式接入；不是全部源记录或工具返回的完整归档。版本目录、current.json 与逐字符核对仍由 archive 维护，语义回顾由 Agent 另行阅读整理，适配器不生成研究结论或自动上传飞书。
