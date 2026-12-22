# 维护配置与既有状态接续

维护配置由 Agent 读取，支持当前项目的 YAML/JSON 或等价自然语言，没有额外的通用执行器。示例见[配置](config.example.yaml)。本次指令优先，模式、来源、授权与工作区范围传给子流程并记录。配置不是写入授权的替代物。

新维护清单的 `workspaces` 每项登记 id、root、sync_config 和 adopted_record，可使用 `relations` 登记 source、target、kind（如 template_adoption）及明确范围。关系引用的 id 必须能在清单或已核配置中定位，不猜上下游。`maintenance` 选择 checks/updates。只检查同步健康时无需调用 knowledge-update；已选模板/规则更新或检查时沿模板采用流程同轮处理已采用能力。

每个工作区的同步配置继续交 workspace-sync。维护配置内路径相对本文件，引用同步配置后其中路径相对同步配置文件。workspace root 不一致、路线重复且目标不同、缺少必要来源时挂起受影响项，其他独立项继续。

旧混合配置无需迁移：其 `workspace` 视为一个明确目标，`adopted_record`、`source_revision`、`knowledge_update`、`github_distribution` 沿原意义用于采用与分发。`private_git`、`drive_download` 原样交 sync，本轮未选或未启用的路线不运行。旧混合配置没有明确本轮维护目的时从任务与现有调用意图判断，仍不能确定才补必要问题，不因字段有默认值执行全部工作。

兼容接续不改写配置、不移动状态，也不重新建立基线。原同步队列、观察状态和逐对象成功回执由原流程负责，维护层仅保留指向子回执的运行摘要。采用记录仍记真实来源版本和本地保留差异，未发布本地改动不能伪装正式新来源版本。

`schedule_ref` 仅指向已经存在的宿主任务。安装或调用本技能不修改它；创建或切换任务需要用户相应授权。执行时核现有写入者和锁，多个维护入口不能并写同一同步队列。恢复从原进度及对象实际结果继续，失败不清成功游标。
