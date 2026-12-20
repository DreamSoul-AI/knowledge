# 对齐记录只读预演

`plan-alignment.py`读取本地保存的完整DocxXML响应，只输出选择依据及可选新XML预演文件，不请求网络、不写源日志。依赖Python3.9+标准库，不需要安装第三方包。

仅适用用户明确选用的h1 TODO/对齐、h2 M/D/YYYY、年月历史结构。文档ID来自当前获准配置，不能复用他人快照；响应必须ok且identity=user，文档ID和revision须匹配，日期必须与快照当前日相同。

```text
python -B -X utf8 scripts/plan-alignment.py --document-id synthetic-log --day 12/19/2026 --current current.json --earlier earlier.json --archived archived.json --preview preview-new.xml
```

current是转日前快照，earlier是同日更早快照，用于核同一ID由未勾到已勾且内容未变；没有日期证据的项留待核。archived是归档后新读快照，必须不早于current。confirmed-id可重复，表示用户明确确认该区块归属该日，不由脚本推测。预演XML以独占创建写入，已存在则失败不覆盖。省略archived/preview只输出候选JSON；preview必须同时有archived。

结果包含closing_day、baseline_revision、selection、unproven；有archived时还包含move_ids、already_archived、needs_fresh_check及预演基线。按区块ID校验原位及内容，手改/重复/过期保持待核。异常退出2，不生成成功假回执；真实写入前仍须再读最新版本，结果未知先核回执再继续。

日期是**用户日志中的显示日期**，脚本不取系统时区、不计算今天。例如同一UTC瞬间2026-01-01T01:00:00Z，用户配置UTC应选择显示日1/1/2026；配置America/Los_Angeles应选择12/31/2025。由调用者按已确认时区解析和核快照，脚本只验证day与快照一致；未配置时区不调用转日/日期推断，只预览受影响步骤。不支持其他任意日志格式，不能伪造本结构适配。

测试使用合成DocxXML：`python -B -m unittest discover -s tests/personal-log`（从仓库根运行）。不提供真实文档ID、日志或账号示例。
