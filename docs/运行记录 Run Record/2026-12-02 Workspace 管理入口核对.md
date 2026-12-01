# Workspace 管理与首次准备入口核对

新增 workspace-management 作为安装／更新的总入口，workspace-install 作为工作区首次准备的薄入口。执行仍由已发布的 knowledge-install、workspace-sync 和 knowledge-update 负责，没有新增脚本、模板或第二套安装／更新算法。原 repository-setup 继续负责仓库创建，四个既有包未修改。

## 有限验证

使用一次独立低推理 Codex CLI 只读执行，实际读取两份候选及按需说明，对七份合成请求给出路由与缺依赖接续计划。输入不预填路由答案，也不授权测试安装或业务写入。

| 请求 | 实际路由 |
| --- | --- |
| 空研发 Workspace，缺本地检出和 knowledge-install | workspace-install，先补完整公开依赖，再沿原首装流程 |
| 只检查已有 Workspace | workspace-sync，保持检查模式不写目标 |
| 只更新已采用能力 | knowledge-update，不处理 Workspace 模板 |
| 仅首装公开 Knowledge，无私有读取权 | knowledge-install 的 Knowledge-only 路径 |
| 只有 workspace-install，缺后端且无私有权 | 补 knowledge-install，公共层可继续，Workspace 未创建／partial |
| 只问管理技能用途 | 仅解释，不安装或操作 |
| 整套 Workspace＋全部 Knowledge 首装 | knowledge-install，沿明确的全量选择 |

七项路由及必要模式、依赖和状态说明符合本次目标。实际命令记录证明执行者读取了新候选，不只依赖旧同名上下文。一次通过不证明所有任务或宿主均有相同行为。

另用原 skill-installer 从固定候选 `d04e113f6df6add5adf32dcddbd93cd5dad5c6ac`，在隔离空技能目录先只装 workspace-management，确认依赖未自动存在；再按指南补 workspace-install，确认 knowledge-install 仍缺；最后从正式 `aa2ea85568138c88a4c067121803d9c269cd6431` 取得完整 knowledge-install。三个完整包逐项回读一致，两个新包各四文件，后端六文件。未安装到真实用户技能目录。

原首装的全量、双模板和无私有权限／恢复路径证据复用，不重复部署或执行业务。新的包没有嵌入私有 Workspace 正文，也没有假设 `workspace-management install` 等宿主命令存在。结构、双语元数据、包内链接与首页收拢核对通过；原四个技能包的字节哈希保留。

## 采用边界

新入口只负责分流和依赖接续。宿主发现、真实新机器、外部账号、运行时、调度启用及平台写入没有在本轮新增验证。完整测试输入、只读输出、bootstrap 原回执及哈希留在维护者任务证据目录，未随公开包分发。
