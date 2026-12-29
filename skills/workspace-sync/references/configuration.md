# 外置配置与兼容

从本次指定、项目 REPO/USER 和既有采用入口定位配置。既有 `config.example.yaml` 是字段契约，不是执行器参数；由 Agent 读 YAML/JSON 或等价自然语言，按对应工具真实用法执行。配置内路径相对其所在文件，工作区内对象路径相对显式 workspace 根，跨文件引用按被引用配置自己的位置解析。保护受限正文和凭据，不打印私密配置。

原字段继续有效：`mode`、`workspace`、`private_git`、`drive_download`。原 `drive_download` 内 roots、pairs、name_map、exclusions、页/项限制以及已配置 checkpoint 和成功回执均原位复用。子配置有方向/删除策略时原样传给 document-sync，不从“同步”推断双向。不存在统一 checkpoint 字段时沿实际 roots 和既有队列找到当前入口，不臆造文件。

旧混合配置中的 `adopted_record`、`source_revision`、`knowledge_update`、`github_distribution` 由 workspace-maintenance 解释。保留原字段，不要求用户当场重写；sync 只读本轮同步相关部分，不因维护字段存在就执行环境更新或分发。若用户明确要混合维护，转 maintain，由其把同一旧配置中的同步部分交回 sync。

新配置可使用 `personal_storage` 登记可选个人保存端：每项含 id、adapter、profile_ref、local_root/remote_root、direction、allowlist、exclusions、receipt 和 verification。此为 Agent 读取契约，不代表已有供应商传输实现。未填不开启；供应商、路径和凭据引用只在使用者外部配置中保存。参见[个人保存端](personal-storage.md)。

本次明确指令优先，并记录有效模式、方向、范围及引用配置的版本/指纹。两份配置声明同一路线但目标、方向或状态入口冲突时挂起该项，不静默合并。项目范围及实际权限不能由覆盖字段解除。

原队列、配对、逐对象成功回执和最近观察保持各自身份，更换上层技能时复用现有状态。维护摘要引用实际入口。受保护文件不存在时先核旧路径与恢复依据，找回原成功状态后再接续。

## 已授权的状态位置迁接

从 USER／配置取得当前运行根，向实际工具传显式 `--state`、`--pairs`、`--name-map` 和所需回执根；不生成项目 `.workspace`。Windows 可采用工具原生的 `%LOCALAPPDATA%/DreamSoul/<工具名>/<projectId>`，其他环境沿其已有原生配置，真实标识只留个人配置。

迁接时成套保留队列、配对、观察、逐对象成功位置和回执引用，核同一账号／云端对象／方向及原范围。先保恢复副本，比较旧新状态，按同输入只读验证后切换配置及调用者；旧新冲突或缺旧基线时保留该项，不从空状态开始。脚本绝对路径及相对回执引用随实际迁移核对，复跑不得重建旧目录或重复传输。
