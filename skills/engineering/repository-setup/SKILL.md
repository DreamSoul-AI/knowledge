---
name: repository-setup
description: 从用途和交付确定新仓库的归属、可见性与适用模板，完成本地Git初始化及首次可验证交付，按授权接续远端。适用于新仓或把已有研究材料首次接入仓库。
---

# 新建仓库 repository-setup

把新项目建成能验证、能接手的仓库。已有仓库只更新规则或能力时使用 `workspace-sync`。

## 1. 确认项目和目标

核对项目用途、维护方、访问范围以及是否已有等价仓库。现有仓库按原对象接续。创建远端前核对组织或账号、仓名、可见性、默认分支和实际授权。目标不明时继续可独立完成的本地准备。

## 2. 用适合项目的模板

资料、设计或管理采用 Workspace 通用模板，代码和代码研究采用研发模板。研究性质的新项目优先用 [RPipe](https://github.com/DreamSoul-AI/RPipe)，项目已确认其他模板或 RPipe 不适用时按项目选择。选用 RPipe 就通过 [GitHub 原生模板生成](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template)建仓。先核对模板 ID、默认分支文件树、目标和 Actions 影响。目标为私有仓时，先完成[原生生成前检查](references/template-and-migration.md#私有仓原生生成前检查)。前置检查通过后，再通过模板页、`gh repo create --template` 或原生 API 创建。创建后核对 `template_repository` 和初始文件树。生成入口使用当前模板，指定旧 ref 或结果不明时按[模板采用与迁入](references/template-and-migration.md)处理。已有仓库继续使用原仓库。

## 3. 验证首次交付

- 核对 Git 根和已有历史，再建立需要的文件。迁入既有研究先保全原历史和在改内容，按明确清单迁到目标基线的研究分支。
- 从实际入口核对模板内部链接、个人文件保护、README 用法及代表性产物。已有运行材料优先回放。本地回放、远端交付和 CI 分开判定，见[首次验证与 CI 接入](references/initial-validation.md)。
- 只执行已授权的提交、推送或发布。远端结果不明先读回实际仓库、分支与提交。报告实际到哪一步、如何打开及具体缺项。
