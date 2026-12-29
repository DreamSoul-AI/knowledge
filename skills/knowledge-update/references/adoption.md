# 持续采用清单与旧名迁移

已有“采用全部正式技能”的确认时，更新模式跟随本轮固定正式来源的主要技能清单，补装后来新增的完整包，再更新已有包。显式选装继续跟随选择，缺少范围记录时只沿已知采用项，不从目录里有多少技能猜全量。个人分支、插件、外部技能、工具和运行环境仍按各自来源处理。

## 入口与范围

采用记录与运行态从现行 USER／个人配置的显式入口读取，不生成项目 `.workspace`。已有状态迁到工具原生根时，`--record` 指向原记录，`--state-dir` 指向成套迁接的采用回执／baselines／backups，`--work-dir` 保持独立；保留安装层、来源版本、选择／排除、原始基线字节及恢复引用。先核旧新内容和相对位置，再做同源预览；记录存在但旧基线或更新回执缺失时先恢复，不把空 layers 或空目录当成首次采用。Windows 原生状态根示例为 `%LOCALAPPDATA%/DreamSoul/Knowledge Update/<projectId>`，跨宿主可见性按实际执行环境验证，不由路径相同推定。

首次安装的 `adoption.json` 现在保留 `selection.mode: all` 或 `selected`。旧采用记录没有此字段时按 `adopted` 处理。已有完整记录可直接用。历史记录中有可信的全量采用确认时，将范围和实际目标补到现有采用记录。`selection.exclusions` 排除项持续生效。

可使用 [update_adoption.py](../scripts/update_adoption.py) 编排一个固定来源和已声明安装层。它复用现有 knowledge-install 的固定来源缓存、[主要清单及正式映射](skill-catalog.json)、knowledge-update 的三方包比较，以及既有 skill-installer 的完整包校验与复制，不另作下载器或文本合并器。

```text
python scripts/update_adoption.py --source <固定来源检出或knowledge-install缓存> --revision <完整commit> --record <已有采用记录> --state-dir <发现目录外的持久回执目录> --work-dir <独立临时目录> --installer <已有install-skill-from-github.py>
```

默认检查，只写外部工作目录的计划与临时比较，不改安装目标和持久采用状态。已获本轮更新授权时加 `--apply`，并用记录中的 `writable:true` 或 `--allow-layer <已经声明的安装根>` 指定可写层。参数只表达授权范围，不授予操作系统权限。项目与用户层分别处理，不把项目写权限扩大到用户目录。需要旧来源时同时给 `--base-source`、`--base-revision`，首次没有基线的重叠差异保留冲突。

CLI 校验固定 Git 检出的完整 skills 文件清单及正文，或复用 knowledge-install 下载缓存的 commit/哈希回执。引用分支先按 knowledge-install 的 `fixed_ref`、`fetch` 取得固定来源，再传此入口。直接调用 Python `reconcile` 的调用方负责传入已核来源，不能将库调用验收宣称为 CLI 来源验证。

同一固定提交的 Git 来源与持久源码基线使用相同的换行判定：文件清单一致，字节一致或仅 UTF-8 无 NUL 文本的 CRLF/LF 不同。保留旧基线的原始字节，文件增删、正文、编码及二进制变化继续报冲突。下载缓存仍按获取回执逐字节校验。

先核已有同提交基线，再写该包安装。独立包的成功状态逐项保存，失败时按 `partial` 回执接续。若安装已经写入而基线或采用回执保存失败，该项给出 `failed`、`installation_status` 和 `installation_written`，先回读安装与旧成功状态，再复跑剩余项。

现有首次安装记录无需转换。需要多层时，可在采用记录或本轮范围配置中表达：

```json
{
  "repository": "owner/knowledge",
  "selection": {"mode": "all", "path": "<项目技能根>", "exclusions": []},
  "layers": [
    {"path": "<项目技能根>", "writable": true, "adopted": ["work-summary"]},
    {"path": "<用户技能根>", "writable": false, "adopted": ["resume-chat"]}
  ]
}
```

`selected` 用 `selection.skills` 保留选择，`adopted` 用各层的 `adopted` 和已核采用状态。上例展示字段结构，执行时使用核实过的真实路径。全量和选装清单只向 `selection.path`（首次安装记录中的 `skills_dir` 也可）指定的层补装。单层记录直接使用该层；多层记录缺少明确目标时照常核对各层已采用项，汇报 `missing-selection-path` 并保留扩展待定。其他层只处理各自记录已采用的包和正式旧名。同一工作区要在两处独立采用全量时分别维护各自的采用记录。安装根、状态及工作目录必须互相独立。结果逐层列新增、更新、无变化、冲突和缺权限，退出 2 表示仍有未完成项，其他已明确层可成功接续。

## 改名和保护

分类来源由 `paths` 映射到稳定技能名，安装后按独立技能名平铺。声明的必需包随所选入口一并核对，例如对话归档需要 conversation-review。产品调研的三个步骤可以分别安装。完整流程按需选择 product-search、product-trial 和 product-analysis。

会议归档旧名 calendar-meeting-archive 迁为 meeting-archive。旧 product-usability-test 改为 product-trial，旧 product-trial-collection 也并入 product-trial，product-trial-analysis 迁到 product-analysis。更新器优先从本机保存的父包基线读取嵌套阶段，缺失时按 `historical_paths` 找旧源基线。仅当实际存在旧嵌套阶段时，先迁出分析包，再在试用包副本中合并原有采集内容与本地定制。旧阶段冲突、被排除或列入 `keep_legacy` 时，原试用包和嵌套阶段保留，已成功的新独立包和备份可供接续。

**复核旧调用**　上一版已独立安装的 product-search 保留原 ID，更新后负责发现产品。先检查采用记录、提示词和定时任务，原先用它做实机采集的调用改选 product-trial，按授权单独采用该包并传入原本地偏好路径。旧 product-usability-test 默认连做分析的调用改为 product-trial 后需明确写出试用后分析，并选用 product-analysis。更新器不自动改调用方、复制个人文件到另一安装或增加新的选装范围。

正式映射固定在随包 JSON，不按相似名字、显示名或使用者临时别名猜迁移。每层分别查旧包与新包，包括仅装旧名及项目新名/用户旧名并存。新包校验、完整读回后，才将退休旧包移到发现根以外的恢复备份；保留额外文件、可干净合并的定制和原换行。旧包与新包各有定制时，以新正式源为共同依据合并，冲突保留原入口，不整体选一侧覆盖。

仍在正式源发布的兼容入口按维护说明保留，例如 `code-architecture-analysis`，全量不重复安装它，明确已采用时可继续核对。`grok-bot-cli`、`gorkbot` 已统一迁移至 `grok-bot`，`cursor` 已合并至 `grok-build`，均在随包 JSON 中声明映射。

用检查模式先列出涉及迁移的包。回读已登记的调用者，更新引用需要其自身范围的授权。调用方仍需要旧名时，在对应层的 `keep_legacy` 列出该旧名，保留原入口并继续其他包。结果中的 `reference_review` 列出本轮退休旧名，按已声明的调用者清单核对引用，在对应文件授权内更新并回读，历史说明保留来源身份。此脚本不遍历全机、不改未知脚本或定时提示，也不以包已换名就声称所有引用已迁接。必须保留旧调用但没有正式兼容入口时，先解决受影响调用者，不伪造一个新兼容技能。

每项成功后保存完整新源基线，后续按该基线继续三方比较。复跑无变化不重写安装或回执，不重复补装/备份/撤旧；失败可沿已成功项接续。Windows 替换文件遇到短暂拒绝或共享冲突时，最多重试三次，每次先复核目标和待写内容。持续失败沿用回滚和备份流程。写前和写后核对人工变化，备份及比较仍不提供跨进程事务承诺。文件回读、宿主 `skills/list` 发现和实际任务执行分别验收，不能把可读目录当成已经在旧会话热加载。
