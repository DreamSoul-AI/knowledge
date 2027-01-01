# Knowledge 安装 knowledge-install

一个入口首次准备公开 Knowledge 与可访问的 Workspace，不要求本机先有 Workspace 检出。Workspace 私有权限不足时，公共技能仍可安装，回执明确列出尚未初始化的 Workspace；恢复权限后沿同一工作目录接续。后续更新交 workspace-sync／knowledge-update。

## 技能还没装时

在 Codex 中直接发送：

```text
请用已有 skill-installer 安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/knowledge-install 的完整技能包，然后用它为我首次准备 Workspace 和 Knowledge。先核对实际安装位置和选择，缺私有 Workspace 权限时继续安装公共部分。
```

也可用宿主已有安装器执行，不依赖私有 Workspace：

```text
python <现有skill-installer目录>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/knowledge-install --dest <宿主实际技能目录>
```

完整目录含 SKILL、元数据、引用和脚本，不能只下载 SKILL.md。下一轮可调用 `$knowledge-install`；目录已写入不等于所有宿主均已识别，按宿主实际发现与重载核对。没有 Codex 内置安装器时，可从公开仓库下载完整技能目录，并准备现有 [skill-installer](https://github.com/openai/skills/tree/main/skills/.system/skill-installer) 的脚本、依赖和许可证，传入其真实入口。此编排不安装 Python 或宿主程序。

## 同一入口预览与应用

需要 Python 3.10+、网络和现有安装器。Workspace 有权限时复用 GitHub CLI 既有身份；没有权限不要为了公共安装重复登录或复制令牌。路径由本人选择，建议工作目录较短且与目标互不包含。Workspace首装默认最小入口为workspace-maintenance、workspace-sync和knowledge-update，分别承接项目检查、资料／模板同步及技能工具更新；仅装Knowledge仍沿原两项workspace-sync／knowledge-update。明确全量选 `--all-skills`，或用 `--skills learn work-summary` 选装。

```text
python <本技能目录>/scripts/install.py --skills-dir <宿主实际技能目录> --workspace <新工作区目录> --work-dir <本轮外部工作目录> --target-type general --all-skills
python <本技能目录>/scripts/install.py --skills-dir <宿主实际技能目录> --workspace <新工作区目录> --work-dir <同一工作目录> --target-type general --all-skills --apply
```

研发目标将 `general` 改为 `engineering`。预览可联网并保存来源缓存、计划及临时模板，但不写技能和工作区目标。脚本默认从来源正式 main 固定提交，后续同工作目录复用 `sources.lock.json`；明确试用分支可用 `--knowledge-ref`／`--workspace-ref`，必须报告为试用，不能冒充正式来源。需要换来源版本时另用新工作目录，由更新技能处理已采用项。

已有 skill-installer 不在默认 Codex 位置时，加 `--installer <install-skill-from-github.py实际路径>`。使用默认位置时读取当前 `CODEX_HOME` 或正常用户目录；它只用于定位安装器，最终技能目标始终来自 `--skills-dir`。

明确只安装公共部分时用 `--knowledge-only`，可省略 `--workspace`。若仍选择整套但 Workspace 不可访问，脚本继续公共层，最终返回 `partial`／退出码 2；查看 `<工作目录>/result.json`，不能只凭退出码认定公共层也没安装。404 可能是私有权限隐藏，不证明仓库不存在。补齐该仓读取权或正确来源后，用同一配置和工作目录复跑，已完成技能不重装。尚不支持把用户提供的任意模板 ZIP 直接当成获准源。

## 保全、结果与未初始化项

通用模板的新导航为 `docs/资料入口.md`、`docs/目录映射.json`，云端映射可选用 `docs/云端资料映射.json`。旧 `.workspace/repo` 只作明确迁移来源：先比较同名现件、保留定制及恢复副本，再切入口；新安装和复跑不创建旧目录。

已有采用记录迁到工具原生状态根时，追加 `--record <现行采用记录.json>`。脚本核仓库和 `--skills-dir` 对应的已声明层，默认复用原选择／排除；原记录、状态回执和基线保持原位，不写入旧项目根，也不把工作目录的新回执当第二份权威。后续更新用 knowledge-update 的显式 `--record`、`--state-dir` 与独立 `--work-dir`。先核当前宿主实际读到的路径、文件和锁，路径字符串相同不证明跨宿主可见。

- 选定来源和目录清单固定；更新器执行前核 Git blob。来源缓存变动或未知目录冲突不静默覆盖。
- 空目标取得模板；已有内容由正式更新器比较并备份，USER 不纳入模板写入。已有技能只报告相同或保留差异，改版与个人定制交 knowledge-update。
- `result.json` 报告逐层实际结果；`adoption.json` 记录采用范围与未完层，成功模板保留 `workspace-base`。后续层失败不撤掉已核实的独立成果。把采用记录入口记入实际工作区的本地配置，供以后按保存的安装根和选择范围更新。源缓存、备份和回执留本机。
- `--all-skills` 以固定公开来源含 SKILL.md 的主要目录为清单，排除旧名兼容入口，不包含 Figma 等外部维护包、插件或个人分支。全量数随正式来源变化，不硬编码旧的 31 项。

| 后续配置 | 为什么仍需单独做 |
| --- | --- |
| 独立工具与运行时 | CLI、Node、CPU 工具等按对应工具说明准备；本入口不安装它们的全局包 |
| 账号与资源访问 | GitHub 私有读取、飞书、邮箱等沿已有授权与本人配置，不复制凭据 |
| 共享资源 | 按共享根和项目映射预览及接入，不因为安装技能创建链接 |
| 定时部署 | 定义文件不等于启用 Heartbeat；要明确宿主、项目／会话、频率、时区与授权 |

## 来源与验证边界

本入口从 Workspace [候选 #124](https://github.com/DreamSoul-AI/workspace/pull/124) 拆出必要首次编排，保留其双模板映射和分层保全做法；原草案保留为证据，不维护第二个 Workspace 安装入口。正式比较算法仍是 knowledge-update，首装仍是已有 skill-installer，没有复制算法或私有规范正文。

原 Windows 宿主验收证明两个更新技能在隔离 CODEX_HOME 首装后被发现并读取完整正文，使用本机协议回执，不代表真实模型业务执行。当前编排的空目标、权限负例及复跑验收见 PR 随附脱敏记录；真实新设备、所有平台、账号与定时启用不因此算通过。

[技能入口](../SKILL.md) · [English](README.md)

显式选择仍发布的旧名兼容包时，一并接入其规范新包依赖；默认全装不增加重复旧包。未知或重复选择仍报错，未放松依赖校验。
