# 产品发现 product-search

[English](README.md) · [技能指令](../SKILL.md)

根据一句话、一个产品或一个渠道找竞品、替代方案和局部参考，交付可回查的清单。

## 安装

请现有技能安装器安装 [完整目录](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-search)，或用已有脚本和实际客户端目录执行：

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/product/product-search --dest <actual-host-skills-directory>
```

保留 SKILL、元数据、references 和根目录资源，安装后核对宿主发现和重载。三个步骤可分别安装，安装技能不授予产品操作权限。

## 使用与交付

“用 `$product-search` 找能把本地材料做成带出处简报的工具，要求同事可以改，先给我候选名单。”也可提供产品名、渠道、已有工具表和平台限制。

从用户原话、交付物或已有产品出发，查找不同实现方式，回到发布者核实产品身份。清单区分发现出处和官方获取入口，写明关联依据、适用条件、未核实项和建议试用步骤。更新已有清单时合并别名并保留原来源。没有联网条件时只能整理已提供的材料。

只找产品不会安装或打开应用。旧版 `product-search` 和 `product-trial-collection` 的试用请求改用 `$product-trial`。明确要求完整调研时，先交清单，再按范围交接选定对象。详见[清单交接](report-handoff.md)。

## 读者偏好

需要时将 [空白偏好模板](../trial-reader-preferences.template.md) 另存为当前包根目录的 `trial-reader-preferences.local.md`。本次明确偏好优先，读取已确认内容或实际交接路径，不依赖相邻安装目录；未填写时用通俗语言。按 [偏好与旧版迁接规则](reader-preferences.md) 保留本地改动，只迁已确认旧 USER.md 的 Part 1 报告偏好，不迁身份或账号。填写后的文件留在本地。
