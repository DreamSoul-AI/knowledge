# 原生工具与边界

调用前发现当前环境对应工具并读取实际 schema。以下为本轮可用接口的关键参数，不是自建 CLI，也不保证其他宿主提供同名能力。

| **目的** | **工具与实际参数** | **注意** |
| --- | --- | --- |
| 列项目 | list_projects({}) | 返回项目身份与仓库信息，不能证明对话 cwd |
| 列对话 | list_threads({limit, mode, source, hostId, archived, cursor}) | recent 含置顶 UI 顺序；history 按 source/host/归档状态分页，不把第一页当全部 |
| 读目标 | read_thread({threadId, hostId, includeTurns:false}) | 先取元数据，必要再开 includeTurns 与游标读相关任务；不承诺不存在的 cwd 字段 |
| 移项目 | move_thread_to_project({threadId, projectId, hostId, source, beforeThreadId}) | beforeThreadId 只用于手动排序项目；同 host，远程对话不能移成无项目 |
| 创建自定义分区 | create_sidebar_section({name}) | 仅在用户方案需要且不存在可复用分区时创建；创建后回读实际 section ID 和成员 |
| 改对话标题 | set_thread_title({threadId, title, source}) | source 沿对象实际来源；只改本次明确要求的标题 |
| 恢复分区位置 | move_thread_to_sidebar_section({threadId, sectionId, beforeThreadId, hostId, source}) | sectionId 使用实际返回值；pinned 为置顶，原顺序用有效相邻锚点恢复 |
| 整区排序 | reorder_section({sectionId, threadIds}) | 传入该区完整成员 ID，每个恰好一次；先回读最新成员，不能用旧清单覆盖并行变更 |

source 取工具支持的 codex/chatgpt，Codex host 使用实际返回值，不硬编码本机。projectId:null 的移出能力仅在平台允许且本次授权时使用。调用时只传当前模式适用参数，不把全部表中参数机械塞进每次调用。

多宿主对象按当前 canonical source、host 和 thread ID 调用。旧侧栏 itemKey、旧记录中的 local 标记、标题与 cwd 不替代当前元数据。遇到冲突先只读重定位对应对象，可靠定位后再执行该条；其他身份明确且在本次范围内的项继续。单宿主沿工具已经明确的身份，不为缺少多宿主字段另造限制。

move_thread_to_project 对新源目录的访问不提供额外授权；若工具提示必须由用户在侧栏移动，报告这个实际限制，不反复调用。工具返回成功后仍回读项目和分区。

批量整理先复用已有分区；新增分区只按当前确认的方案创建，不复制个人例子的固定名称。移动、改名、分区内排序和置顶顺序是不同变更，分别核对实际状态。`reorder_section` 会接收整区顺序，因此提交前把刚回读的所有成员纳入清单，每个实际 ID 恰好一次；发现并行增员或移出时先更新顺序方案，再操作。

工具报错不等于状态必然未变。按真实 ID 回读目标和来源分区：若已完成，只记录结果、不重试；若批次部分完成，仅处理回读确认仍缺的对象；状态仍不明或权限/能力明确受阻时停止该项并报告。

handoff_thread({threadId, destinationHostId?, followUpPrompt?}) 是另一种会影响 Git/执行位置的操作；不能移动调用者自身，运行目标可能被中断。普通项目归属修正不调用它。若本次另有明确授权，读取其最新说明并用 get_handoff_status 按返回 revision 核对完成状态。

Git 只读核对可在明确目标目录使用 git rev-parse --show-toplevel、git remote -v、git worktree list --porcelain。对另一对话，这些只能证明被检查目录的身份，不能冒充该对话当前实际 cwd。不要读取应用内部状态来绕开工具缺失。

## 置顶能力查找与顺序回读

先按功能发现宿主当前的侧栏移动入口，再读实际 schema。当前 Codex 工具为 `move_thread_to_sidebar_section`；`list_threads` 默认 recent 结果的 `pinnedThreads` 给出置顶 UI 顺序和一基 `pinnedIndex`。置顶不需要更改项目或执行目录。

1. 操作前保存目标身份、原分区和有序置顶清单，按本次位置要求或适用偏好找到目标应插在谁前面
2. 已明确授权时传 `threadId`、`sectionId:"pinned"`，精确插入使用 `beforeThreadId`。Codex 的 `hostId`、`source` 沿实际对象取得。要接某条之后时，从刚读到的清单找它的后继作为 before 锚点，不编造 after 参数
3. 末尾没有后继时，不传 before 只是采用目的分区的默认顺序。之后重新调用 `list_threads`，按实际 UI 有序结果核对是否符合指定落点，不先宣称末尾成功
4. 比较读前与读后目标位置、相邻锚点及其余对象相对顺序。若有用户并行调整、锚点失效或结果不明，先回读现状再判断，不用过期整表覆盖新顺序

查找时用 `sidebar` 和 `move` 作为工具检索关键词，再读命中工具的当前 schema。它们是检索词，不是另一个 CLI 命令。工具未提供的能力如实说明，不改内部数据库来补齐。
