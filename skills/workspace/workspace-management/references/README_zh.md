# 工作区管理 workspace-management

用一个入口选择安装和更新路径。不是把几种执行算法并入一个技能，也不改原调用名。

| 请求 | 继续使用 |
| --- | --- |
| 第一次建立 Workspace | [工作区安装 workspace-install](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/workspace-install) |
| 已有 Workspace 同步 | [workspace-sync](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/workspace-sync) |
| 只首装 Knowledge，或整套首次安装 | [Knowledge 安装 knowledge-install](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/knowledge-install) |
| 维护工作区关系、采用模板规则或统筹能力更新 | workspace-maintenance（读取完整已审叶包，安装前核正式发布可用性） |
| 只更新已采用技能或工具 | [knowledge-update](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/knowledge-update) |

## 单独安装后怎样接依赖

先查看宿主实际技能目录及已有采用记录，只读取本次所需入口。依赖不存在且本轮授权包含安装时，使用宿主已有 skill-installer，从公开仓库安装缺失的完整目录。仅检查时可直接读取可访问的固定正式包，完成能做的只读检查并说明剩余缺口。例如首次准备工作区可安装 `skills/workspace-install`，随后按它的说明补 `skills/knowledge-install`。将正式来源固定为一个提交，沿用本次目标、权限和排除项；显式试用版本照实记录。已有目录先核对，不能把新安装器对“目录已存在”的拒绝当作可覆盖的理由。

```text
python <已有skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --ref <固定正式提交> --path skills/workspace-install skills/knowledge-install --dest <实际技能目录>
```

只传尚未安装的路径。实际入口来自本次安装位置；不要假定所有宿主、用户及项目都共用一个目录。不必先下载私有 Workspace，公开依赖即可取得；公开 Skill 安装不等于私有模板已经接入。宿主安装器本身缺失时，沿 [knowledge-install 启动说明](https://github.com/DreamSoul-AI/knowledge/blob/main/skills/knowledge-install/references/README_zh.md#技能还没装时) 接续，不复制登录或安装算法。

## 例子

- “在空目录准备一个研发 Workspace”：进入 workspace-install，缺 knowledge-install 就先补完整包，再按其原脚本预览／首装；不默认装全量其他技能。
- “这台新机器把 Workspace 和全部 Knowledge 一起准备”：进入 knowledge-install，按明确的全量选择执行；无私有读取权时继续公共层，Workspace 留待接续。
- “检查这个已有 Workspace 的模板规则有没有更新”：进入 workspace-maintenance 的检查路径，不写目标或为了检查悄悄安装缺依赖。确需缺失依赖来执行检查时说明实际缺口，沿本轮允许的准备范围处理。
- “只更新我已装的几个技能”：进入 knowledge-update，不顺带换 Workspace 模板。

原 knowledge-install、workspace-sync、knowledge-update 和 repository-setup 的调用及文件都保留。创建 Git 仓库仍由 repository-setup 负责，不因增加总入口改变它的职责。管理名只是 Skill 调用名；没有 `workspace-management install` 或 `workspace-management sync` 命令。

[Skill](../SKILL.md) · [English](README.md)
