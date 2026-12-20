# 输入与断点

顶层 schema 为 `todo-collection/v1`，`now` 是带时区 ISO 时间；`max_age_seconds` 默认 86400。`sources` 是本次配置的全部来源，`hub` 是已获准读取的当前中心条目，`state` 是上次输出的 next_state，首次可省略。来源遗漏不能由脚本自动发现，调用方须对照配置清单。

来源字段：id、kind（log/message/meeting/task/conversation）、authorized 布尔值、pages 数组。每页 from/to 是单调整数游标，from 必须等于该来源当前成功游标；正常有变化页 to 大于 from；无变化终页可 from=to 且 items=[]、has_more=false；complete=true 表示这一页正文及规定组件完整，不是整源分页已结束。末页 has_more=false 才说明本批读完。observed_at 是实际读取时刻；components 覆盖 log/message 的 body/comments/replies、meeting 的 actions、task 的 body、conversation 的 messages。分页缺失、未来/过期采样、组件缺失或明确 error 都保留缺口。一个来源失败不丢弃其他来源已成功的页，也不越过失败页。

每个 items 条目是一项已核对的义务：matter_id、obligation_id、record_id、revision（非负整数）、source_ref、identity_basis、title、remaining、completed 布尔值、disposition（ai/human/review）。身份键与依据来自明确的共同事项/交付引用，不能仅把相似标题换成同一键。progress 可记录已完成部分。脚本不判断这些字段是否符合原文，Agent 必须核证。不同来源同一义务用相同 matter_id/obligation_id，保留各 source_ref；交付不同必须使用不同 obligation_id。

hub 条目使用同一 matter_id/obligation_id，附 task_id 与 status。ready/in_progress/blocked/completed 均视为已有原单；completed 抑制新派。若来源记录已看录像，但 outstanding 是二面决定，应记录 completed=false、disposition=human、progress=录像已看、remaining=由本人决定二面。已答三点与欠沟通流程用两个 obligation_id。

每轮重新根据当前Hub状态评估已缓存候选，无变化时可能再次输出同一稳定ID；调用方必须按candidate_id幂等合并，不能把重复呈现当新任务。输出 candidates 的 candidate_id 是稳定的事项/义务二元组 JSON 字符串；action 为 upsert_candidate 或 append_to_existing，executable 恒为 false。不输出可直接调用的 task.create 请求。suppressed 保留完成证据的定位。coverage 的 status/gap/cursor 说明实际覆盖；candidate_count=0 不表示覆盖完整。

next_state 仅保存来源游标与候选的结构化摘要/来源引用，用于本地幂等，不保存令牌或原文。使用者负责按原资料权限保管。脚本无远端连接，仅在显式 --output 时原子写指定本地结果。报告保存成功后才接纳 next_state；脚本不原地更新输入。

撤权或本轮配置遗漏的来源从结果及next_state的候选引用与游标移除；多源候选仅保留仍授权来源，标题亦不沿用撤权来源。重新授权后从零全量读取；旧state属于敏感历史快照仍需按原权限保管，脚本不自动删除其他文件。
