# 批次输入与待办交接

## 一、统一批次

`--batches` 接受批次数组或 `{"batches": [...]}`。每个批次对应 profile 中一个稳定来源 ID；由领域技能按原授权读取并核完整性后生成。例如：

```json
{
  "batches": [
    {
      "source_id": "work-comments",
      "status": "complete",
      "cursor": {"read_revision": 3},
      "items": [
        {
          "record_id": "example-comment-reply-id",
          "title": "附件清单核对",
          "text": "请资料负责人核对附件清单，并回报缺项。",
          "url": "https://example.feishu.cn/docx/example#example-block",
          "version": 3,
          "created_at": null,
          "updated_at": null,
          "author_id": "example-author",
          "mentions": ["example-owner"],
          "parent_id": "example-comment-id",
          "source_status": "active"
        }
      ]
    }
  ]
}
```

所有值都是匿名示例。`cursor` 是领域读者自己的完成位置或版本凭据，原生 opaque 分页 token 原样保留；它不保证接口具有严格增量能力。`version` 可为非负整数或非空字符串，真实创建／修改时间为带时区 ISO 或 null。原始创建时间不能用本次观测时间补齐。

`status` 可为 complete、partial、failed。局部或失败批次可附 `error`，保留该源旧缓存与断点，未完成的新记录不纳入成功收件。遗漏的启用来源也显示缺口。`source_status` 为 active、resolved、deleted，保持平台事实；本地 unread、read、archived 由独立状态维护。没有再返回一条旧记录不会自动删掉它。

原生读者自动附 `scope_key` 和读取前的 `base_cursor`，提交时与当前状态比较；不匹配就保留新状态并报告来源缺口，防止较慢的旧读取覆盖已推进断点。既有 Agent 批次可继续省略这两个兼容字段；有断点的编排器应从同一输入快照取值，保留其适用来源范围。

快照顶层有 `items`、`changes`、`coverage`、`coverage_complete`、`next_state`，下轮沿用其中 next_state。`changes.new` 和 `changes.updated` 为条目 ID 列表。每条稳定 `id` 是来源范围与原记录 ID 的 JSON 二元组字符串；命令行标记时必须作为一个完整参数传入。原始账号和 URL 可能包含在其中，按个人资料保管。

## 二、交给待办收集

收件正文是原始资料。Agent 先核真实身份、责任及回复／后续决定，再按已安装 todo-collection 的 `references/input-contract.md` 构造已审观察，交其 `scripts/reconcile.py`。保留原 `source_ref`、记录 ID 与事项／义务身份；归并器并不做自然语言责任提取。

例如，只有“新版说明供参考”时保留普通收件；明确“请资料负责人核清附件并回报”且已核其身份时，可生成一项待办候选。一个收件串可以没有义务或有多个不同交付。同一义务来自多个来源时，沿既有身份合并依据。候选输出仍由原待办流程供本人选择，实际日志和任务中心写入沿其原授权办理。

本地已读或归档只说明收件处理状态，不能证明业务完成、取消义务或远端评论可以关闭。
