# 产品试用 product-trial

[English](README.md) · [技能指令](../SKILL.md)

用 Computer Use 从真实起点试用产品，记录获取、安装或网页版进入、首次成功和后续使用。交付体验报告、覆盖表和实际产物。

原 `product-usability-test` 和 `product-trial-collection` 的试用任务统一改用 `$product-trial`。AI 操作时可记录入口是否易找、错误能否恢复等可用性线索。判断目标用户的真实感受需要另有真人参与的证据。

## 安装

请现有技能安装器安装 [完整目录](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-trial)，或用已有脚本和实际客户端目录执行：

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/product/product-trial --dest <actual-host-skills-directory>
```

保留 SKILL、元数据、references 和根目录资源，安装后核对宿主发现和重载。三个步骤可分别安装，安装技能不授予产品操作权限。

## 使用与交付

“用 `$product-trial` 从官网开始试这款软件，用给定材料做一页简报，检查导出后能否修改。试完先给我看。”说明入口、平台、操作权限、自由使用时长或总时限和交付位置。没有 Computer Use 或访问条件时，交代受阻的位置与未测范围。

默认按[角色抽取规则](../role-sampling.md)从公开访谈抽取角色，也可提供角色或直接指定任务。角色来源与模拟假设分开写。先记录自然路径，再做指定对比和独立补测。只做指定任务时注明已给条件。已安装的产品保留实际起点，未经历的安装步骤标明未测。

操作前、进入补测前和交付时汇报。保留事件编号、产物、覆盖分母和阻塞原因。模拟感受不能当作真人反馈或市场比例。安装、注册、付费、发送、删除及权限变更按授权执行，保护私人资料，不自动发布。

要求测量交互时，例如“逐功能报告点击、不同控件、输入、对话、人工接手、重试和耗时”，按[交互操作记录](interaction-recording.md)在各功能下补一行汇总。操作前固定起点与完成判据，沿原事件分记网页Browser Use与桌面Computer Use，交接不重算；初次路径、返工和补测分别保留。缺证写未知，不能用工具调用数代替点击或用下载提示判定交付。普通试用不强制增加统计。

试用可独立完成。需要找候选时先用 `$product-search`。明确要求试用并分析时，先保存体验报告，再衔接 `$product-analysis`。要求分阶段时等明确继续，补测不取消暂停。继续分析直接复用已确认材料。详见[报告保存与交接](report-handoff.md)。

## 读者偏好

需要时将 [空白偏好模板](../trial-reader-preferences.template.md) 另存为当前包根目录的 `trial-reader-preferences.local.md`。本次明确偏好优先，读取已确认内容或实际交接路径，不依赖相邻安装目录；未填写时用通俗语言。按 [偏好与旧版迁接规则](reader-preferences.md) 保留本地改动，只迁已确认旧 USER.md 的 Part 1 报告偏好，不迁身份或账号。填写后的文件留在本地。
