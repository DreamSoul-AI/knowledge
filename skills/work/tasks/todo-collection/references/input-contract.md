# 输入与断点

顶层 schema 为 `todo-collection/v1`，`now` 是带时区 ISO 时间；`max_age_seconds` 默认 86400。`sources` 是本次配置的全部来源，`hub` 是已获准读取的当前中心条目，`state` 是上次输出的 next_state，首次可省略。来源遗漏不能由脚本自动发现，调用方须对照配置清单。

消息四来源的配置、元数据与规范化前置可用 [消息覆盖合同](message-coverage.md)。它调用同一 v1 对账器，不将通知或留言板等同于 IM 读取。coverage 额外输出 `committed_pages`，供上层仅保存真正提交页的元数据；不改变旧 v1 items 的含义。

来源字段：id、kind（log/message/meeting/task/conversation）、authorized 布尔值、pages 数组。每页 from/to 是单调整数游标，from 必须等于该来源当前成功游标；正常有变化页 to 大于 from；无变化终页可 from=to 且 items=[]、has_more=false；complete=true 表示这一页正文及规定组件完整，不是整源分页已结束。末页 has_more=false 才说明本批读完。observed_at 是实际读取时刻；components 覆盖 log/message 的 body/comments/replies、meeting 的 actions、task 的 body、conversation 的 messages。分页缺失、未来/过期采样、组件缺失或明确 error 都保留缺口。一个来源失败不丢弃其他来源已成功的页，也不越过失败页。

每个 items 条目是一项已核对的义务：matter_id、obligation_id、record_id、revision（非负整数）、source_ref、identity_basis、title、remaining、completed 布尔值、disposition（ai/human/review）。身份键与依据来自明确的共同事项/交付引用，不能仅把相似标题换成同一键。progress 可记录已完成部分。脚本不判断这些字段是否符合原文，Agent 必须核证。不同来源同一义务用相同 matter_id/obligation_id，保留各 source_ref；交付不同必须使用不同 obligation_id。

hub 条目使用同一 matter_id/obligation_id，附 task_id 与 status。ready/in_progress/blocked/completed 均视为已有原单；completed 抑制新派。若来源记录已看录像，但 outstanding 是二面决定，应记录 completed=false、disposition=human、progress=录像已看、remaining=由本人决定二面。已答三点与欠沟通流程用两个 obligation_id。

每轮重新根据当前Hub状态评估已缓存候选，无变化时可能再次输出同一稳定ID；调用方必须按candidate_id幂等合并，不能把重复呈现当新任务。输出 candidates 的 candidate_id 是稳定的事项/义务二元组 JSON 字符串；action 为 upsert_candidate 或 append_to_existing，executable 恒为 false。不输出可直接调用的 task.create 请求。suppressed 保留完成证据的定位。coverage 的 status/gap/cursor 说明实际覆盖；candidate_count=0 不表示覆盖完整。

next_state 仅保存来源游标与候选的结构化摘要/来源引用，用于本地幂等，不保存令牌或原文。使用者负责按原资料权限保管。脚本无远端连接，仅在显式 --output 时原子写指定本地结果。报告保存成功后才接纳 next_state；脚本不原地更新输入。

撤权或本轮配置遗漏的来源从结果及next_state的候选引用与游标移除；多源候选仅保留仍授权来源，标题亦不沿用撤权来源。重新授权后从零全量读取；旧state属于敏感历史快照仍需按原权限保管，脚本不自动删除其他文件。

## 明确撤回（v1 兼容扩展）

条目可选 `withdrawn` 布尔值，省略等于 false，不改变既有 v1 输入含义。明确撤回必须是 `withdrawn=true`、`completed=false`，并提供非空 `withdrawal_basis`，仍需完整稳定身份、来源、revision 及其余原字段。它撤回的是该 source/record 对义务的支持，不是删除整个义务或远端任务。撤回观察保存在 next_state 原 sources 中；所有仍授权来源均撤回时，当前候选被抑制为 `obligation_withdrawn` 并保留依据。部分来源撤回时仍核其他有效来源，不能将已撤回来源的 disposition、remaining 或 completed 用作当前判断。

后续较低 revision 不能恢复撤回记录；同 revision 改写仍失败。更高 revision 重新建立义务须提供非空 `reopening_basis`。重跑同一输入、从撤回前旧 next_state 消费同一撤回增量，以及从最新 next_state 消费空终页，均不恢复候选。调用方须持久保存最新成功结果和 checkpoint；若故意回滚旧 state 并漏掉撤回页，纯本地函数无法知道未来撤回，不能声称可从任意旧快照自动恢复最新事实。重接旧 checkpoint 必须重读其后所有增量；撤权后仍沿上述全量重读规则核当前状态。

无变化页、失败页、未选中均不撤回候选。失败页的撤回及其他修改整个页不提交，保留最后成功游标。完成仍用 completed，不能代替撤回。sources 中保留的撤回依据是历史证据，不应当作当前有效支持。

### 后续决定与既有义务

每轮先把新会议决定、完整回复与用户纠正匹配到当前未完的 `matter_id/obligation_id`，再更新已审观察。核对决定的作出者、实际交付、适用范围与先后关系。后来的提议或知会不能仅凭时间较新覆盖原安排。已明确的取消、替代、缩小范围和责任转交分别记录，完成的交付仍按完成证据处理。

同一评论可支持多个义务。若新决定只取消旧材料审核，而同评论内的市场试采仍需审核，只对前者生成撤回观察。决定消解整个旧义务时，逐条核对其仍有效的来源支持，对确已被该决定取代的旧 `source/record` 更新 `withdrawn=true` 与 `withdrawal_basis`，后者同时保留旧依据和新决定的直接定位。仅撤回一条来源的支持时，其余有效支持继续保留。替代交付另用准确的新义务身份，不沿用旧标题猜配。

更新沿现有 `revision` 的单调规则执行。它是规范化已审观察的版本，后续决定可产生新观察，不要求平台原文已被编辑。原平台修订号、消息修改时间与新决定的时间和定位分别留在原读取记录及依据中，不伪造原文版本或修改时间。由现有来源适配维护该观察与本地游标的映射，不为应用决定推进未读的远端分页。旧 checkpoint 接续时重放其后的已确认决定增量，再输出缓存候选。结果与新状态保存成功后才接纳新断点，缺读或未返回继续保留原候选并报告缺口。

## 今日选择与日志交接

可选顶层 `selection` 数组，每项提供 `matter_id`、`obligation_id`、`selected_today` 布尔值及非空 `selection_basis`。身份必须在当前 cache 中唯一匹配；同批重复身份报错。选中已撤回或已完成而不再 outstanding 的义务报错，不悄悄恢复。未选中的记录保留候选，不产生删除或取消。

选中项可附 `actual_progress_confirmed=true` 与非空 `progress_basis`。它表示有已核的实际进展（不等于整项完成），默认 false；选择符号本身不能作为进展依据。输出 `log_handover` 保留稳定身份、sources 与两类依据，`executable=false`。只有选择时 `new_item_checked=false`、`existing_item_action=preserve_existing_progress`；有实际进展证据时前者 true、后者 apply_confirmed_progress，由日志流程核对其配置后采用。此字段仅为交接建议，不是直接勾选命令；如果目标日志的勾选表示全部完成，须进一步核完成证据。

脚本不选择工作/私人目标，不保存日志版本或覆盖日志原稿。接收者先核本次合入授权、用户配置、原事项及最新日志，保留人工勾选和移动，已有项补依据而非重插；回读实际路径/版式/链接及无关范围。未选项留候选汇总，不维护第三套当日完成清单。每次交接重新提供本次 selection，next_state 不将今日选择永久缓存为未来安排。

消息来源的可用性status与作者状态分开。经原生message_type=system及已审排除依据确认的非义务系统事件，可按[消息合同](message-coverage.md#native-system-events-with-unknown-authors)显式保留sender_status=unknown/sender_id=null；原消息ID、账号来源及真实时间仍必需。不对普通未知作者、义务、不可用记录或失败页降级放行，旧v1输入和游标语义不变。
