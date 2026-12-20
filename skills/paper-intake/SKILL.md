---
name: paper-intake
description: 将给定论文链接、标识或 PDF 核验后收入现有论文库，查重并维护分类、索引和入库记录，接续已授权的多目标同步。适用于单篇或明确论文清单入库，不代替文献综述、论文精读或全库整理。
---

# 论文入库 paper-intake

把明确指定的论文收入现有论文库，交付可打开的文件、正确索引及已选同步目标的结果。全文精读和文献综合沿本次另外明确的范围完成。

## 1. 核验身份与实际文件

读取项目规则及现有论文库、分类、索引与入库记录。核对出版方、DOI、官方预印本或机构仓储，确认完整题名、作者、标识与实际版本。按稳定身份、路径及内容哈希查重。相同版本复用，其他版本保留关系。打开实际 PDF 检查可解析性、内容与版本，失败或来源限制按[校验与入库](references/intake-validation.md)处理。

## 2. 保存并检查索引

沿已有目录归档，再写课题索引、入库记录和受影响导航。保留人工修改和正确的旧成果，重跑只补缺。打开最终文件和条目链接，核对版本、重复项与计数。库位置不明时先保存已核实材料和本次实际覆盖。

## 3. 按真实类型同步

已选同步目标逐一处理。配套 Markdown/Docx 用 [document-sync](https://github.com/DreamSoul-AI/knowledge/blob/main/skills/work/document-sync/SKILL.md)，提供目标、方向、对象身份与基线；PDF 和其他格式走各平台正常文件入口。结果不明先查原对象，失败只补对应目标。网盘目录写入和云端已读取分别记录。见[同步与上游交接](references/intake-delivery.md)。

先报论文、版本及新增或复用结果，再给真实本地或云端入口。回给 `literature-search` 稳定身份、阅读深度、索引和未完成目标。另见 [中文用法](references/README_zh.md)和[English guide](references/README.md)。
