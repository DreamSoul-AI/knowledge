# 发布快照核对

本页用于核对本轮已确认的发布范围，不决定该向谁分享，也不授权写入。现有发布回读继续核正文、格式、引用与真实位置。需要重复核验多板差异、旧图片归属或评论锚点时，使用只读的 [check_board_publication.py](../scripts/check_board_publication.py)，依赖 Python 3.9+ 标准库，无网络或业务写入。

## 输入和本轮范围

保存同一文档、同一截取范围的写前及写后 DocxXML JSON，保留文档 ID、修订、实际 H1–H6 路径、原生留言与图块 ID。范围比对区分整篇和 `fragment`，并核对 `mode`、`requested-start`、`requested-end`、`keyword`，包括字段是否缺失，不能只因起点相同就认为范围一致。脚本按这些实际值定位，不预设某一平台分组深度、固定板数或姓名。

在本轮清单中分别登记：

- `boards`：各板的 `board_baseline`、`snapshot`、要核对编号的 `numbered_groups` 及 `items`。事项用 `contains` 或 `citation` 定位，`expected_groups` 写本板已确认应出现的完整标题路径列表，空列表表示本板本轮不应出现该项。重复与错组都会报差异
- `images`：写前和写后快照。检查旧图块是否仍在原标题组，并跟随或嵌在原稳定留言 ID 下。只有明确允许替换旧图块时，才在 `replacements` 填新旧块 ID 对应，不靠重新编号猜图片归属
- `comments`：前后 DocxXML 与评论 API 保存页。整组比较须按分页顺序保存至 `has_more:false`，核评论 ID、API 锚点、解决状态。能在正文片段中定位时，还核对原留言和活动评论标记。局部回读可用 `focus` 指明评论，已确认的解决状态变化用 `expected_solved` 明列

快照读取失败、文档或片段不可比、分页不完整时，脚本拒绝输入。图片缺少可比的相邻留言时不报通过。片段外评论只能核已取得的 API 信息，不能据此称正文定位已核全。`excerpt` 是容器节选，不代表整个顶层块；本工具没有新增节选容器的完整留言解析，不能从范围字段相同推导全文或容器覆盖完整。

## 运行和结果

从技能目录运行，三个参数依次是快照目录、清单、场景键。路径由本轮输入提供，不在技能里保存机器位置。

```text
python -X utf8 scripts/check_board_publication.py examples/board-publication examples/board-publication/manifest.json accepted
```

这份 [合成清单](../examples/board-publication/manifest.json) 演示两个板都保留共同指南、只有其中一个板含限定事项，旧图和评论仍属于原留言。它不是默认发送名单或真实用户资料。

JSON 结果输出到标准输出。退出码 `0` 表示本轮已配置检查通过，`1` 表示有实际差异，`2` 表示输入或证据无效。差异结果用于定位受影响项并按现有授权修正，结果未知时先回读，不直接整组覆盖或重发。

本工具只验证清单选择的事项、编号和保存的关联证据，不做全文保真证明，也不核图片字节、颜色、访问权限或实时平台状态。没有相应证据时如实保留未核，不能以离线通过代替真实发布与页面回读。
