# 待办候选对账

`reconcile.py`是离线、只读来源的结构化对账器；输入为已由调用者获取且核对身份/授权/分页完整性的JSON，不登录、不查询真实平台、不发送或创建任务。Python 3.9+标准库。

```text
python -B -X utf8 scripts/reconcile.py synthetic-input.json --output synthetic-result.json
python -B -X utf8 -m unittest discover -s tests -v
```

输入模式及来源身份、组分和cursor见[输入合同](../references/input-contract.md)。输出candidates仅表示待人工/AI处理的建议，executable恒false，existing任务仅附证据，已完成不重派。跨来源只有经核实同一matter_id/obligation_id才合并；不凭相似标题自动去重。

每页整页验证后才推进cursor；错误页保留缺口、不越过，已完成页保留。终页可为空且不推进。重跑按同一个candidate_id幂等合并；每轮重新核当前Hub状态，因此新完成可抑制旧候选。若来源之间完成状态冲突，标记review由调用者核证，不把观看录像当二面决定，不把已答问题当沟通流程已交。

v1兼容增加可选withdrawn/withdrawal_basis和更高版本reopening_basis；明确撤回保留在next_state，不因空页或旧revision恢复。多源只撤一条时仍核其余依据。selection单独生成非执行log_handover，区分选做与实际进展，禁止凭预览勾号直接补日志完成。输入和接续限制见合同；不能回滚旧state并跳过撤回增量，再要求离线函数推知最新状态。

`--output`为用户指定独立本地路径，原子替换结果；不能等于输入。先核该路径是否属于本任务并获得覆盖授权，脚本不自动写真实日志/中心。仅在结果已保存并核对后接纳next_state；响应不明先回读，不能盲目推进。checkpoint包含脱敏结构化标题、来源标识和剩余事项，仍须按原资料权限保存，禁止提交私人内容。

`prepare_sources.py`在已审来源快照前增加四类消息配置、稳定范围身份、逐页元数据和通知定位缺口。运行与合成例子见[消息覆盖合同](../references/message-coverage.md)。它不获取真实平台数据，平台opaque分页令牌需由原读源工具映射为本地整数序列，不能跳过失败。直接`reconcile.py`的v1输入继续支持。
