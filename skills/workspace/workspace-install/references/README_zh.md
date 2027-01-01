# 工作区安装 workspace-install

Workspace首装默认最小入口含workspace-maintenance、workspace-sync、knowledge-update，覆盖项目检查、资料／模板同步及技能工具更新；显式选装／全装和已有采用记录仍沿原范围，不默认全量。

第一次准备 Workspace 的专门入口，执行仍调用 knowledge-install。默认通用或研发模板加两个必要更新技能，不默认全量安装。已有工作区同步请用 workspace-sync；只装 Knowledge 或整套首装请直接用 knowledge-install。

## 没有本地 Workspace，也没有 knowledge-install

先用宿主已有 skill-installer 从公开来源取得完整依赖，只传缺失目录：

```text
python <已有skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --ref <固定正式提交> --path skills/knowledge-install --dest <实际技能目录>
```

按实际安装位置读取它的 [SKILL 和使用说明](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/knowledge-install)。相对路径不可读时，继续用此公开入口定位和取得，不要求先 clone 私有 Workspace，也不凭猜测创建模板。安装器自身缺失时，沿该依赖的公开启动说明准备。安装完整包并核对后，可在下一轮由宿主发现；能读文件、宿主发现与实际执行分别核实。

随后使用同一个已发布脚本：

```text
python <knowledge-install实际目录>/scripts/install.py --skills-dir <实际技能目录> --workspace <新工作区> --work-dir <外部工作目录> --target-type general
python <knowledge-install实际目录>/scripts/install.py --skills-dir <实际技能目录> --workspace <新工作区> --work-dir <同一外部工作目录> --target-type general --apply
```

研发仓库将 general 改为 engineering。目标、模式、正式源和授权都传给原流程，读取其计划、逐层结果和采用记录，不把 workspace-install 当成另一个 CLI。已有目录保留，实际差异由原更新器判断。

## 没有私有权限时

私有读取失败可能表现为 404；先按已有身份和目标核对，不据此认定仓库不存在，不复制凭据或公开私有规范。knowledge-install 可继续公共依赖首装，同时报告 Workspace unavailable、整体 partial／退出 2。恢复获准读取环境后，沿原工作目录接续已完成部分。只选择公共安装则转 knowledge-install 的 Knowledge-only 路径，不把它称为已准备 Workspace。

旧 knowledge-install 的两类模板、全量和无权限分支证据复用；本入口只新增路由，不宣称重跑全部部署。单独安装的 workspace-install 不含私有模板、安装器或另一个更新算法。实际账号、运行时、共享链接和调度继续沿原规范单独配置。

[Skill](../SKILL.md) · [English](README.md) · [管理入口](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/workspace-management)
