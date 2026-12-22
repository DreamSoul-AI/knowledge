# 分页、编辑与回执恢复

## 完整读取

外层卡片分页和每个串的回复分页独立维护。保存每页请求游标、完整 CLI 信封和实际对象标识；只有 has_more=false 才结束。服务端给出非空 page_token 但 has_more=false 时不续读。拒绝循环游标、跨对象拼页、失败页和同 ID 内容冲突。重叠但内容相同的记录按 ID 合并。

评论在分页期间编辑时可能混入不同版本。发现冲突后重新读取该串，旧成功断点保持原样。评论总数不是完整性的充分证据。读取成功但其后又有新回复属于新变化，发布前仍要重新读取。

## 编辑与拟稿绑定

保存文档版本（如可得）、根评论、引用、状态及完整回复的指纹和回复 ID 集合。根评论正文变化、后续回复变化或相关正文更新都重新审阅；工具结果中的无关计数不作为业务依据。不能只比较创建时间或根作者。

本包 scripts/review_state.py 的 fingerprint 绑定这些字段；输入 card 的 reply_list 必须先用已拉全的回复替换。文档版本变化可能仅因无关改动，命中后由 Agent 判断受影响范围，不机械重做整篇。

## 回执未知

写入前持久保存目标文档/评论、当前账号、完整拟稿、基线回复 ID 和指纹；状态标为 prepared，发起请求前标为 sending。超时、进程中断或响应未保存均按 unknown 处理，不自动再次发送。

重新拉全同一对象的回复：

- 同一作者、正文相同且原基线中不存在的 reply_id：保存 recovered_present 与实际 ID。该结果只证明回复存在，不表示新问题已答完。
- 基线里已存在同文同作者：already_present，不重发。
- 多个匹配：hold_duplicate_matches，先核对实际重复，不自动删除。
- 未完整读取：hold_incomplete；完整回读仍未匹配：hold_unknown_write。缺席可能源于延迟可见、编辑或删除，不证明请求未执行。再次核对记录或取得可确定的失败证据前不重发。

平台未提供幂等写键时，客户端无法保证网络故障下的严格 exactly-once；这里提供保守恢复和避免盲重试，不宣称自动重试也绝不重复。

## 本地辅助程序

脚本不访问飞书、不推断问题语义、不自动发布、不维护远端断点。merge_pages 接收以下本地 JSON：

```json
{"operation":"merge_pages","pages":[{"request_cursor":"","response":{"ok":true,"identity":"user","data":{"file_token":"example","file_type":"docx","comment_id":"example-comment","items":[],"has_more":false}}}]}
```

执行 `python -B scripts/review_state.py input.json --output merged.json`。失败不替换旧结果；成功只保存本地完整合并。CLI 响应可能含身份信息，按原资料权限保管，不打入技能分发包。

复杂状态判断由 Agent 在同进程导入 decide；参数 complete 需要调用方确认整个串已读全，不能自行设 true 掩盖缺页。返回 draft_ready 仍是待审稿状态，不是发布授权。无证据、未知账号、跨文档草稿等问题仍由主流程先核对。

验证 `python -B -m unittest discover -s tests -v`。合成测试覆盖编辑、120 页、重叠/冲突/失败分页、回执未知与同文不同作者；测试不证明实时网络故障被自动恢复。
