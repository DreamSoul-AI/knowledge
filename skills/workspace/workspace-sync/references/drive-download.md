# 云盘资料接收

仅在本轮要求或配置选中 `drive_download` 时使用，方向为云端到本地。根目录、本地映射、排除和记录位置来自使用者配置；示例默认停用。检查只准备队列和证据，不写正式本地资料或成功基线。目录发现和接续用随包队列及现有 Drive 工具。正文比较和传输继续用 document-sync 与适用的下载或导出工具。

## 一、发现原件

先读实际项目规则、既有云端树、本地目录映射及逐文档成功回执。由当前可用的 lark-auth-reuse 复用同一身份和环境的授权，再按 lark-drive 的现行参考使用 lark-cli，代表本人读取时显式 `--as user`。本轮有效身份结果可复用，资源拒绝不直接要求重新登录。

首次从已配置根目录逐层读取文件和文件夹的完整分页，保存本轮开始时刻、根范围、各目录读完状态及未完页。快捷方式保存自身与目标的类型、token 和位置，以原件 `(type, token)` 去重；真实归属和读取权限须核实，指向范围外的目标不自动扩进本轮。Wiki 等间接入口沿现有适配解析真实对象，不把节点或快捷方式 token 当正文 token。

后续有可靠增量能力时沿有效游标读取，并补查未完成目录、失败和未配对项；缺可靠游标时继续分页核对所选树。不能只按修改时间截断，或因目录快照未变就跳过正文。每轮把发现的原件与实际配对及正文成功记录作差：曾列入目录但没有本地正文或成功配对的原件仍要入队，旧失败不因本轮未再次出现而消失。目录读取失败或分页不完整标为覆盖缺口，不记首次全量发现完成，也不推进该范围成功游标；已核实的独立原件可继续。

## 二、运行队列和续跑

用 [feishu_pull_queue.py](../scripts/feishu_pull_queue.py) 读 Drive 目录页。每个配置根使用独立的本地 checkpoint，绑定真实根 token、工作区、本地前缀和排除项。状态文件留在使用者现有的私有运行配置位置。所有子命令使用相同的根、路径和排除项。已有配对从实际配置及成功回执读取，按原件键（如 `docx:<token>`）传入当前工作区相对路径；清单优先于队列上次验证过的路径。检查模式只在内存中比较队列。

```text
python feishu_pull_queue.py --state <私有状态.json> --workspace <实际工作区> --root-token <核实的根> --local-prefix <相对落点> --pairs <已有配对.json> scan --lark-cli <现有CLI可执行文件> --pages 20 --limit 20
```

明确进入更新模式时给 `--persist`，每读完一页即写下接续位置。区间内再次启动用同一 checkpoint 和参数。已有一次发现完成时，新的一轮加 `--next-pass` 启动下次扫描，仍有分页未完时继续原扫描。已有分页位置暂时失败时，下一轮先重试该页；连续两次仍失败时保留缺口和已验证的逐项回执，下次由根目录重新核对。只读当前待办用 `queue`。需要排除时可重复传 `--exclude`，值是原件键或已映射的相对路径。新配对始终检查身份和空目标。返回的 `discovery_complete` 只表示目录覆盖，正文状态另读 `ready`、`outcomes` 和 `issues`。

同一根由同一个执行方串行运行从重新核对队列到传输及回读的流程。状态更新自身有写锁，读到锁后先确认有无在跑的写者；重试前回查最后一笔动作。丢失旧分页位置时，保留已有配对和失败记录，重新核对该根。可处理当轮已完整列完父目录的独立原件；若不能证明新目标无冲突，先保留该项。

### 已登记的云名称映射

云目录名不能直接作为本地路径段时，仅对已核实的原件类型、token 和完整云名称登记单个本地名称；不全局替换斜杠或其他字符。运行配置可用 `drive_download.name_map` 指向本机 JSON，并在同组全局参数中传 `--name-map <名称映射.json>`。例如：

```json
{
  "folder:example-folder": {
    "cloud_name": "model/benchmark",
    "local_name": "model／benchmark"
  }
}
```

`local_name` 必须是一个安全路径段，原有私有目录、配置文件、路径穿越和重名保护仍生效；可选 `parent` 进一步限定已核实父目录。原件身份或云名称不匹配时留待核，不套同名映射。登记保存在 checkpoint 的 `windows_names`，兼容已有同形记录，跨页和后续扫描继续使用；与旧登记冲突时停止，不静默改写既有配对或目标。

检查仅在内存中采用登记，更新沿原 `--persist` 保存；没有额外参数时仍会核对已保存登记。新登记不会伪造漏扫子树已完成：在下一轮根扫描或已获准的父目录重读中实际发现该原件。同一父级、原件键的旧 `unsafe local name` 记录可在匹配后清除，其他冲突保持。云端名称、token 及原响应不重写，正文仍沿 `--pairs` 的实际路径与最新成功基线。

Name bindings are opt-in: pass `--name-map` with exact `type:token`, `cloud_name` and a single safe `local_name` (optionally `parent`). Existing `windows_names` registrations and `--pairs` remain in use. Mismatched identities/names, unsafe targets and collisions stay blocked; this is not global sanitization or a rename of the cloud object.

## 三、确认落点并传输正文

已有配对优先使用实际路径、已登记例外和同一配对最新成功回执，包含后续上传成功建立的新基线；不拿旧下载记录覆盖它。仅云端修订号和树位置不能替代双侧正文基线。

新原件按根映射、真实父子关系及已采用的本地目录规则确定目标，核对非法名称、同名占用、路径逃逸和现有在途稿。目标不唯一时只保留受影响项。 命中仓库或 Agent 配置文件时，保留对象和原因，沿工作区的规范更新入口另行处理。先准备显式队列：原件键、来源位置、实际本地目标、类型、修订或内容观察、方向、独立回执以及未处理原因；目录映射不会自动给 document-sync 增加递归范围。

Docx 正文交 document-sync，传 `download`、原件身份、实际路径和同配对最近的成功双侧快照／指纹；用其现有状态判断与内容核对处理无基线、仅云端变及双侧变，保留人工稿。结果未知先回读已知对象，不重复创建或覆盖。普通文件用 lark-drive 下载原始字节。旧版文档、电子表格、多维表格和幻灯片分别预选 DOCX、XLSX、BASE 和 PPTX 导出，按当前平台能力、项目约定及所需原生结构核对保真后再落盘。画板、会议记录和其他未能可靠保真的类型记录缺口与原因。素材、图形源码、引用映射或原生结构无法完整保存时保留待接续，不强行转换。

本地写入沿 document-sync 的写前重读、备份、临时文件与原子替换；核实源版本未变、正式入口和依赖可回读后，才由该流程更新同一配对基线。权限不足、保真未证实、目标占用、人工稿或正文冲突分别留原因和证据，不拖住其他独立项。只准下载时不顺手上传本地增量；实质冲突沿原配对保留。

## 四、写后回读和接续

发现记录和正文成功记录分开保存。每处理一个原件，在同一组全局参数后运行 `record <回执摘要.json>`。摘要含队列的 `key`、`scan`、`local_path`、`status`、`evidence`。成功状态为 `downloaded` 或 `reused`，另外给实际 `source_revision`（修订号或文件摘要）、`local_sha256` 以及现存回读收据路径。失败用 `denied`、`unsupported`、`conflict`、`pending-verification` 或 `failed`，附具体原因。未验证成功、仅有目录或部分资源不清除旧基线。接续先核已完成和结果未知项的实际状态，再补未完页和失败项。正文及依赖相同且同配对已回读成功时复用，不重复写入；不能只凭旧修订号或文件存在跳过现况核对。

范围内已跟踪原件本轮缺失时，先核覆盖、权限和移动，保留本地资料及配对，不传播删除或自动重建。记录发现覆盖、排除、已下载／复用、待核、失败和下次入口；覆盖完整与正文全部落盘分别报告。私有 Git 仍只纳原允许清单，不因下载成功自动加入。

[工作区路径对照](workspace-paths.md)处理位置变化；[文档同步](https://github.com/DreamSoul-AI/knowledge/blob/main/skills/work/document-sync/SKILL.md)处理逐对正文；[配置示例](config.example.yaml)只提供停用字段，不代表已启用生产任务。


## 五、持续核对已有正文配对

目录发现与新增下载之外，每轮还要核对范围内已有 Docx 全文配对，不能只筛本轮新建或未配对原件。由当前执行方按现有权限取得本轮完整 XML 观察，与同配对最近一次成功回执比较；量大时在私有观察记录中保留轮转位置及未覆盖范围。新原件仍走原队列，同一实际工作区只保留一个正文写入方。

用随包 [reconcile_existing_docx.py](../scripts/reconcile_existing_docx.py) 只读比较：

```text
python reconcile_existing_docx.py <本轮请求.json>
```

请求字段为 `workspace`、`receipt_root`、队列 `state`、全文 `pairs`、本轮 `observations`，以及上次的 `previous`。`pairs` 按 `docx:<原件token>` 保存 `url` 和工作区相对 `local_path`；只接原件全文链接，不接区块锚点。`observations` 按同一键给经权限核对、完整读取的本轮 XML JSON 回执路径，不拿旧快照冒充本轮读取。快照含 `ok: true`、`identity: user`、`data.document` 中的 `document_id`、整数 `revision_id` 和 XML `content`。

成功回执需含同一 `key`、`local_path`、`local_sha256`、`source_revision`、成功 `status` 及 `origin_layout`（兼容 `source_notes`）中相邻 `remote-xml.json` 的文件哈希。队列保存该回执的 `evidence`、`verified_path` 和对应指纹。旧成功记录可沿 `last_result` 校验；后续失败保留 `last_success`。若后续上传已产生更新的成功基线，先沿原配对接入该基线再比较；证据格式不符就保留待核，不降回更旧基线。

脚本只读本地正文、队列和回执，输出结果，不调用飞书、不写正文或推进成功基线。输出 `next_previous` 由执行方另存为观察状态，并作为下一轮 `previous`；它不替代成功同步回执。`new_count` 只计新增或改变的观察，`rows` 仍保留所有本轮状态；相同输入重复运行不重复报新。云端修订增加但结构化正文及引用相同，不单独报内容变化。

`unchanged` 复用且不重写；`local_changed` 保留在改稿；`remote_changed` 沿原方向与授权交 document-sync；`both_changed` 交该技能判断兼容增量与真实冲突，不直接覆盖。资源待验、回执不全、权限不足或缺本轮观察分别保留原因，继续独立项。已由使用者接受的缺件可由部署传 `closed_exceptions`，只关闭对应资源例外，不跳过所属文档。写入前仍重读源和目标；观察后继续发生的人工修改不能由旧结果覆盖。

摘要分开列新增下载、存量变化和仍待核事项。报告本轮实际覆盖及未读范围，不把重复观察去重当作已完成同步。

### 已配置的删除同步

部署已明确选择 `delete: remote_to_local` 时，原件按稳定对象 ID 确认删除后，沿 document-sync 的[删除同步](https://github.com/DreamSoul-AI/knowledge/blob/main/skills/work/document-sync/references/workflow.md#删除同步)核对映射、当前本地指纹和恢复依据，再删除对应现行本地文件并回读。读取失败和目录分页缺项各自保留原因，改名或移动沿现有对象映射更新位置。写回对象级删除回执，配对登记 tombstone，下一轮遇到同一删除状态复用结果。没有选择删除同步的部署沿原配置处理缺失侧。
