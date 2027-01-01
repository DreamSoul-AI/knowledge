# 可选的本地批次核验

只对已核准、已取得的同批 Docx 观察、接收回执和资源使用[本地验证程序](../scripts/verify_workspace_sync.py)。已有状态与回执符合下述格式时，可附带本地 Git 核验。其他路线、历史格式、纯 Git 或无完整 XML 的批次沿用[原验收](delivery-verification.md)。不要为通过检查补造数据、清空成功基线或重新下载。

## 准备清单

以下是同一组匿名样本。假设当前目录含 sample 子目录，使用者也可将清单内各位置换成真实绝对路径。正文和资源相对于 workspace 解析，证据文件相对于调用目录解析。准备与验证须使用同一目录。只接受可信本机清单、已核对的受权路径和可信 Git 检出，避免输入中含有未经审阅的外部路径。

将下列内容另存为 request.json。

```json
{
  "workspace": "sample",
  "source_state": "sample/state.json",
  "receipt_files": ["sample/receipts.json"],
  "observations": [{"key":"docx:abc","path":"sample/observation.json"}]
}
```

在 sample 内准备三份 UTF-8 JSON 文件及 body.md。正文内容为三个 ASCII 字符 abc，不带换行或 BOM。真实数据须来自已有同步回执。

- state.json

```json
{"scan":2,"objects":{"docx:abc":{"seen_scan":2}}}
```

- observation.json

```json
{"ok":true,"identity":"user","data":{"document":{"document_id":"abc","revision_id":1,"content":"<p>abc</p>"}}}
```

- receipts.json

```json
[{"key":"docx:abc","source_revision":1,"status":"reused","local_path":"body.md","local_sha256":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","resources":[]}]
```

## 使用步骤

从技能根目录运行，使用 Python 3.11 以上版本和标准库，附带 Git 核验时需本地 Git 和完整对象。指定新的输出路径，程序不覆盖已有文件。准备失败时不要继续使用旧输出。

```sh
python -I -B -X utf8 scripts/verify_workspace_sync.py --request request.json --prepare-out pinned.json
python -I -B -X utf8 scripts/verify_workspace_sync.py --request pinned.json --json-out detail.json --markdown-out summary.md
```

新批次固定本次状态文件、观察及回执的 SHA-256，不能由此证明初始内容正确。历史复核在第一条命令追加 --reference-report 和可信旧报告路径，要求旧报告的 request_sha256 匹配未改动的原清单，按原 input_sha256 取值。已准备的清单有 original_request_sha256，仍需保留原清单、固定报告和同批状态副本。勿用新一次准备覆盖旧差异。证明文件、改名材料和资源分别验收，不在上述固定输入集合内。

## 适用字段

- 按 scan、seen_scan 与稳定 ID 算覆盖差集。observations 可附 sha256，同 ID 不可重复。exclusions、extra_allowed 每项给 key 和 reason。receipt_files 从旧到新，同一 key 后一条优先。resources 接受 path 和 sha256 对象数组，或路径到摘要、路径到含 sha256 对象的映射。
- 常规状态为 reused、downloaded。authoring-preserved、local-newer-preserved、local-changed-preserved、pending-verification 要有 exceptions，逐项给 key、kind、reason、proof。kind 取 author、newer、active 或 partial。只有已确认的活动写入 active 可解释正文哈希变化。外置资源在 external_resource_paths 精确列 path、reason、proof。证据可读性不能证明理由正确。
- 可选 git 给出 checkout、head、base、commits、payload_paths、rows、absent_paths。使用独立干净检出，提交为完整对象 ID。payload_paths 列全部变动，含改名前后路径。rows 逐项给 path、source_sha256、target_sha256、blob_oid。仅明确允许时使用 allow_eol、allow_trailing_newlines，字节相等单列。禁止 remote_check，远端按[私有 Git](private-git.md)独立回读。
- 核改名时将回执路径列入 external_proofs 的 path，准备命令追加 --rename-receipt 和同一路径。回执给出 commits 中的 base、head 及 renames 数组。每项给 key、old_path、path、sha256 和 source_proof。源回执含相同 key、previous_local_path、local_path、local_sha256 和 moved 为 true。逐项检查旧位消失、目标路径及身份，目录映射的语义另核。

## 看结果

先看短摘要和错误分组，再按 ID 回查 detail.json 中的 errors、preserved、observations、files、resources、git_targets、git_files 和 renames。输出含私有路径与对象，留在本地。哈希流量 hash_bytes 已含 JSON 读取，json_parse_bytes 为其中解析量，git_compare_bytes 包含比对两端，不能直接相加。elapsed_seconds 只覆盖验证段。

只有验证命令退出 0 且报告 passed 为 true 才可称指定确定性检查通过。输入变化先对齐批次，缺项、资源变化和身份冲突保留断点。仅将需判读的保留依据、真实语义变化和冲突交给 AI。XML 可解析不保证原文完整或渲染等价，固定 Git 目标核准不说明现行本地内容一致。程序不写生产基线，不发起同步，不代替云端回读。

[隔离测试](../tests/test_verify_workspace_sync.py)使用临时合成数据及本地 Git。运行 python -I -B -X utf8 tests/test_verify_workspace_sync.py -v 即可。
