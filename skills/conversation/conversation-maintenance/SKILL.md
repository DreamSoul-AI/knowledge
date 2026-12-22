---
name: conversation-maintenance
description: Inspect and maintain the environment of selected conversations, including attachment and historical agent relationships, and clean only the authorized objects with verified readback. Use for conversation environment inspection and maintenance; sidebar organization belongs to conversation-management.
---

# 对话维护 conversation-maintenance

核实指定对话的当前环境，清理已获准的关联，保留业务工作和可恢复的依据。检查可以直接交结果；需要执行时复用本轮有效授权，不把检查和每项常规核对都变成提问。

## 确定对象与当前状态

先从本次指定或已有项目配置取得范围，核当前 source、host、thread 身份、挂载对象及用途。同名、同 cwd 和旧侧栏键只帮助定位，不能证明重复。范围未配置或范围来源不可用时，记录具体缺口，不扩大到整台host或全账号；其他明确列出的独立目标仍可查。分清当前运行角色、历史关系、PR或工作树展示、磁盘目录及远端资源；一类清理不自动处理另一类。

优先用原生列表及关系工具。清单不完整或对象不可读时，留下具体缺口，继续独立可查部分。获准的内部元数据诊断按当前版本限定只读范围，不读取聊天正文、媒体或凭据来补路径，也不写内部数据库清关联。

## 子智能体与权限核验

用户说清理对话里已完成的子智能体时，先核持久子对话实体与父子关系，不只查当前运行角色。`list_agents` 为空不表示历史子对话不存在；`read_thread` 返回 `notLoaded` 表示实体未加载，不表示查不到。按已知真实 childId 读取实体，另核任务完成、结果收取、当前用途与后代依赖。

先在宿主完整工具目录发现 `mcp__codex_app__read_thread`、`mcp__codex_app__delete_thread`，不能只搜 agent、close、release 后就报告没有接口。已明确授权永久删除、确认结束且不再需要并保全必要证据的子对话，直接使用 `delete_thread({source:"codex",hostId:已核实宿主,threadId:真实子对话ID})`，按先孙后子执行并回读精确实体及父子边。该工具永久删除原记录，不是保留历史的解除注册；`remove_attachment`、归档或中断不能替代。缺少非破坏解绑接口，不等于缺少删除接口。

获准向原对话交办时，直接写出上述接口名、实际 hostId、精确 childId 清单、证据位置、已批准动作和回读要求，使用[原生适配中的交办模板](references/native-adapters.md#明确交办模板)，不只说“清理闲置角色”。沿用已确认的有效授权，不能继续套用已被本人新授权取代的旧限制，也不扩大为其他对象或未来周期的永久删除许可。

权限核查分开记录当前 sandbox/approval 声明、保存策略、实际工具发现和原始拒绝。被其他对话创建不证明缺少 Full access；当前 Full access 也不能倒推创建时权限，或证明所有操作都会通过。工具未发现、shell 启动/语法错误、OS 权限和宿主策略拒绝分别判断；真实拒绝停止同一路径，不写内部配置或换入口绕过。

## 判断与执行

1. 按当前用途将对象列为可处理、应保留或未知，附当前身份、处理理由和恢复依据。PR合并、目录干净、目标空闲都不能单独证明该移除。保留当前 cwd、脏工作树、在途交付和仍需使用的入口。
2. 将有效授权映射到精确的对象集合和动作。只检查就交完整候选；已经明确批准的集合直接执行。一次试清理不扩成今后自动清理。磁盘、分支、历史对话删除与解除展示各按其实际范围处理。
3. 用宿主支持的原生操作，发前重读当前对象。工具若只作用于调用者，必须在正确的获准上下文执行；不能捏造 threadId 参数。跨对话协调消息需有用户明确许可；日常check不为盘点自动唤醒业务对话。不能进入对应上下文时交精确待执行清单，不从自己的清单删除后声称目标成功。
4. 每项保存操作返回和写后状态。返回未知、部分失败或中断后先回读，已经缺席的不重做；用户并行新增的对象单列解释。确认是权限、审批或宿主的确定拒绝时，停止同一受限路径的后续同类请求，保全在途结果和断点，继续独立可行项。报告实际拒绝，不能换入口或用内部存储绕过。
5. 分开业务动作、写后状态和回执落盘。原生动作成功但回执写入失败时只补回执；不能因本地输出失败重复解绑。原生 delete_thread 会永久删除原记录。仅在本轮确实授权这种删除、原始审计记录无须保留或所需证据已保全时，核真实父子关系和在途依赖，先孙后子。同一明确范围不逐项再问；关系状态或当前角色列表都不能证明可删。

## 验收与接续

逐项比较前后对象集合，确认恰好处理批准集合、其余对象保持，所保留目录和必要Git状态仍在。数量变化只是辅助，404或不可读不等于已删除。保存实际结果、失败、未知、恢复方式和下一检查点；部分成功不报全账号清空。释放空间、token节省和性能另取实测证据。

具体身份、调用者作用域和部分失败见[原生适配与案例](references/native-adapters.md)。分区、排序和项目归属用 conversation-management；获准磁盘/分支收尾用对应仓库工具。定时调用可用[Knowledge 定时定义](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-conversation-maintenance)，技能本身不创建调度。
