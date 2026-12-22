# 定时对话维护 scheduled-conversation-maintenance

[English](README.md)

调用独立[对话维护技能](../../skills/conversation-maintenance/SKILL.md)，按使用者选定范围检查关联及环境，交出可处理、保留、未知对象与精确依据。可将本地运行名称设为「每日对话维护」；周期、时刻、时区、项目和承载对话由实际配置决定，共用定义不固定。

将[配置示例](config.example.yaml)保存到项目的本地配置位置，填范围来源、输出与检查点。默认execution.mode为check，不创建任务或自动清理。真实执行填写适用于本轮的approved_cleanup和授权出处，逐对象指定动作；不要沿用个人历史试清理授权。原生工具仅作用调用者时，执行依赖正确上下文，无法进入时交待执行清单。

先读[提示词](prompt.md)按相同配置手动试跑，核对象集合、保留项、未知项和重跑行为。用户确认具体安排后，按automation-install用宿主原生入口配置并回读；本技能和示例不会创建承载对话。人工试跑、任务启用和自然触发分别记录。

scope.targets 每项使用 source、hostId、threadId 三字段。能回读对话元数据仅说明身份可核；附件接口只作用于调用者时，无法读取其他对话的附件要单独记覆盖缺口。

未配置 targets 或范围来源不可用时，只记具体缺口，不扩成全host或全账号。日常check不为盘点唤醒业务对话；跨上下文消息协调需有用户明确许可。技能使用正式Knowledge定义URL，单独安装不依赖运行时automations目录。

侧栏维护在示例中默认关闭。按需配置 `execution.sidebar_maintenance` 的检查/执行模式、`scope.targets` 内精确目标、授权与当前用途规则入口。跨工作区检查由维护技能编排，原生移位沿 conversation-management；按已确认用途或明确暂停/恢复决定处理，不凭idle转区。保护手动变更，先核待定动作再重试，执行后回读精确位置及非目标顺序。移位不改变业务运行、项目/cwd/Git/权限或系统归档；覆盖不足列候选。定义本身不部署或启用调度。
