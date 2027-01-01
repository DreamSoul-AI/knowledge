# AGENTS规则链检查与预算维护

资料工作区、研发仓库及调用本技能的其他已选项目都使用同一检查器和预算维护程序。它们不依赖DreamSoul目录、个人账号或新配置加载器；程序可直接调用，不需要模型逐份读规则正文来核算大小。大小检查只读；预算调整只在已有明确策略及原采用范围内执行。

## 一、命令和接口

需要Python 3.10或更新版本，仅使用标准库。从完整技能目录运行：

```sh
# 一个项目的全部规则层级；没有给预算时只核算，不推定客户端默认。
python -B -X utf8 scripts/check_agents_budget.py --root /path/to/project --summary

# 已由调用方核实预算时检查。重复root可批量核已明确选择的多个项目。
python -B -X utf8 scripts/check_agents_budget.py --root /path/to/docs --root /path/to/repo --budget-bytes 65536 --summary

# 只检查一次实际执行目录的生效链，不扫描无关兄弟目录。
python -B -X utf8 scripts/check_agents_budget.py --root /path/to/repo --cwd /path/to/repo/src --budget-bytes 65536 --summary
```

也可导入`scripts/check_agents_budget.py`，调用`inspect_project(root, budget_bytes=...)`或`inspect_chain(root, cwd, budget_bytes=...)`取得字典；既有维护程序可直接调用CLI或这两个函数。标准输出只有JSON，不打印规则正文。日常给Agent的回执用`--summary`只输出计数、最坏链和首错；程序需要完整清单时不加该参数，完整JSON按原调用者证据位置保存，不整份带入模型。退出码0表示指定范围的测量完成且没有已知超额，1表示已知链超出传入预算，2表示测量不完整或参数错误。未传预算的0只表示测量完成，不等于客户端预算足够。

多个root各自核算，不能把不同项目当成一次会话的全部环境。不同项目有不同有效预算时分别调用接口，不用同一个数覆盖所有项目。多环境单会话的共享预算应由调用方按实际环境顺序另行核对，本工具不假称取得宿主resolved值。

## 二、检查什么

- 清点各层的AGENTS.override.md、AGENTS.md及显式指定fallback。原始清单保留同目录被覆盖文件，但生效链每目录最多选一份；空override也会挡住普通AGENTS。空白正文不占实际正文预算。
- 逐条计算从实际项目根到目标目录的有效链，给文件字节数、链字节数和KiB（1024字节）。`max_chain_bytes`取各链最大值；`inventory_bytes`只是文件清单总量，不能当成预算需求，兄弟目录不合并。
- 默认根标记为.git，支持Git工作树的.git文件；遇嵌套项目从其最近根重算。没有根标记时只核目标目录；可显式传`--root-marker NAME`，或用`--no-root-markers`禁用向上查找。传入root限制可读范围，不会为找标记向该范围外探测；若真实项目根在范围外，调用方应先扩大到已确认项目根再检查。
- 默认排除.git、.tmp、.shared、.venv、venv、node_modules、__pycache__，输出中逐项列出；`.git`元数据始终排除。自有规则若放在其他默认排除目录，调用方可用`--no-default-excludes`及`--exclude-name`明确范围，不把排除项称为已检查。
- 不遍历目录链接／重解析点。指向外部的规则链接不读取，文件无法读、非法UTF-8或边读边改都报告不完整，不能把未知按0字节报通过。运行不写配置、采用状态、成功基线、缓存或项目控制目录；输出文件由现有调用者选择位置。

文件选择和累计规则依据已核[固定Codex实现](https://github.com/openai/codex/blob/60f833706f78dd3b923817d27484e6c6b1d79684/codex-rs/core/src/agents_md.rs)。这是一种本机文件测量，不模拟所有客户端、远端环境或会话加载。其他Agent产品可复用字节清点，但不能默认沿用Codex的发现顺序和预算。

## 三、什么时候由维护流程调用

用户选择工作区模板更新、研发仓库规则维护或首次采用后，由原流程在预览阶段程序化调用检查器，对合并后的候选链先核一次；实际采用后再核受影响范围。只读检查无需用户逐份审规则文件。全项目检查供发现下层超限，已确定执行目录的链模式供精确核验，两者不重复拿文件清单总量配预算。

调用方负责传入实际选择的项目、根标记／fallback及经核实的预算。先读现有个人和项目配置，保留手设值、0值、更高值、项目覆盖和托管限制。只读检查器不读取用户完整TOML或推断信任／profile／启动覆盖；需要调整时使用下节独立预算程序，不改变安全设置或调度。

首次采用可引用同一固定Knowledge版本的本参考，不为一个字节检查默认全装维护依赖。实际程序需要时按原选择补齐完整维护包，不能只复制孤立脚本就声称完整技能已采用。

## 四、按已授权策略自动调整

`scripts/manage_agents_budget.py`需要Python 3.11+。它复用同一检查器，仅处理显式选中的项目`.codex/config.toml`顶层`project_doc_max_bytes`，不写用户全局、信任、权限三键或凭据。先plan，已有维护授权且条件明确时同一流程直接apply，不要求用户每个项目重复确认。

```sh
# 默认只预览，参数从实际配置与本次已确认策略传入。
python -B -X utf8 scripts/manage_agents_budget.py --root /path/to/repo --config /path/to/repo/.codex/config.toml --policy fill-missing --effective-budget-bytes 32768 --effective-budget-source verified-client-default --max-budget-bytes 131072
# 执行时在相同参数后追加：
# --apply --receipt /private/tool-state/this-run.json --authorization existing-maintenance-decision
```

32768、131072和路径只是调用示例，不是跨版本默认或统一产品上限。调用方明确策略、继承预算来源、余量和上限；程序不从参数字符串推断真实授权。策略可复用原配置，不创建统一隐藏状态目录。详细计划／回执可能含私人路径，备份含原配置，须留明确私有位置，只给Agent短摘要。

- 当前预算已覆盖实际最大链即no-op，不为预留余量插入无谓项目覆盖。缺项目键时可传已核继承预算与来源；未知只挂起受影响项，不冒称宿主resolved值。
- 不足时拟值为`ceil((实际最大链 + 余量) / 量化单位) * 量化单位`，必须在调用方明确上限内；没有上限不任意增大。
- 默认`preserve`；`fill-missing`只补缺值；`raise-managed`需原回执及当前完整配置指纹证明归属；`raise-explicit`仅用于本轮明确可改显式低值的授权。显式0及足够高的值继续保留。
- 只编辑一个顶层整数，保留其他字段、注释、换行及文件权限。规划后重读规则选择／字节数和配置，变化则重预览；等长正文不影响预算尺寸判断，不把该指纹冒称正文全版本锁。
- 原子替换前再次检查，保存备份及prepared/applied回执；回执失败仅在文件仍等于本次输出时回滚，发现手改保留并标recovery_required。这是乐观并发保护，不承诺任意编辑器的跨进程事务锁。
- 恢复用`--restore <原回执> --authorization <具体恢复授权>`，只回本次预算键，其他后续修改保留；预算键另改则拒绝。写前拒绝退役项目`.workspace`作为回执或备份落点，不重建旧根或清空基线。

API为`plan_budget`、`apply_budget`、`restore_budget`。CLI退出码0需结合action/configuration_written区分预览、no-op和写入；1为策略保留或条件受限，2为失败／未知，不把这些状态全压成成功。文件写回、客户端读取和实际规则遵守分开验收，不为预算恢复已停止的权限实验。

## 五、验证

在Knowledge仓库根可执行：

```sh
python -B -X utf8 -m unittest discover -s skills/workspace/workspace-maintenance/tests -p test_agents_budget.py -v
python -B -X utf8 -m unittest discover -s tests -p test_manage_agents_budget.py -v
```

针对性验证包含兄弟目录不混算、override／空文件、UTF-8字节、根标记、嵌套Git、fallback、范围排除、未知不报通过、只读和批量CLI。预算程序另以临时配置实际写入、恢复、CAS／失败保护和真实项目no-op验收；宿主热加载、自然定时及所有外部Agent的实际读取不由这些测试证明。
