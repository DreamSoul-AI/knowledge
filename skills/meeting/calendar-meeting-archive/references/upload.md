# 上传与增量归档

仅在本次要求上传或已有上传配置时使用；复用 `lark-drive`、`lark-doc`、`lark-shared` 与 `lark-cli`，全程 `--as user`。

## 优先交给 Document Sync

- 先完成负责人判断与逐成果复用判断（已有合规正式稿直接复用，只需补记录或传输时不重整纪要）。
- 已安装或指定 `document-sync` 时，读其 `SKILL.md` 并传入本地成果清单、逐类目录映射、已有文档链接/标识、适用规范与独立 `receipt`，固定使用 `direction: upload`、`conflict: stop`、`delete: false`（相对路径按 `document-sync` 配置文件目录解析）。
- 本技能按「实际场次 + 成果种类 + 归档作用域」保存配对与 `receipt`；同步失败或冲突保留本地成果，不绕过冲突重导。未采用 `document-sync` 时走下方独立飞书上传。

## 目标目录与去重查找

- 从指定 `/drive/folder/` 链接取 `folder_token`（类型不明用 `drive +inspect` 核对；知识库节点走 `lark-wiki`）；各成果种类（记录 / 纪要 / 建议）分别核实目标目录与受众，不把本地同名目录直接当云端位置，不自动上传未列入范围的原文或音视频附件。
- 查找已有成果：先查清单映射，再列目标目录全分页或按标题召回并核对正文来源与场次：

```powershell
lark-cli drive files list --params '{"folder_token":"<folder_token>","page_size":200}' --as user
lark-cli drive +search --query "<30字以内的标题片段>" --only-title --doc-types docx --folder-tokens "<folder_token>" --as user
lark-cli docs +fetch --doc "<文档链接或token>" --detail full --as user
```

- 确认存在同场同类同作用域多人稿时，按 [云端多稿核对与归结](reconciliation.md) 归结后再交付正式稿；无法确认同源时保留待确认，不覆盖或重导。

## 创建、局部更新与评论保护

- 首次创建默认转为飞书在线文档，同一目录串行导入（`+import` 仅用于新建，不用于更新已有文档）：

```powershell
lark-cli drive +import --file ./minutes.md --type docx --name "<正式标题>" --folder-token "<folder_token>" --as user
```

- 更新已有文档前先重读最新正文并与基线比较：无变化跳过；仅更新无重叠冲突的局部，保留人工修改（用 `lark-doc` `+update` 与刚读到的区块 ID），重叠差异列待确认。
- 可能影响评论锚点时，先用 `drive +list-comments --solved-status all --need-relation`（处理卡片回复分页，必要时 `+list-replies`）完整备份正文、版本与评论恢复依据，保护承载评论的区块。

## 核验与恢复

- 导入仅返回 `ticket` 时，用 `drive +task_result --scenario import --ticket <ticket> --as user` 查结果，不重复创建。
- 超时或结果不明时先查已知 token、导入任务与目标目录，确认未成功再有限重试；单场失败不阻塞其余场次。
- 上传成功后回读正文（内容、标题、表格、引用）并核对所在目录，记录原文哈希、docx token、版本与 `receipt` 到本轮独立清单。
