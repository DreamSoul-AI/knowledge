# 投资调研 investment-research

从已授权的公司材料或原稿开始，核对客户选择、公司权属、交付窗口与付费依据，给出是否值得继续核实的判断、关键反证和具体追问。

## 一、适用请求与输入

适用于公司投资初筛、竞争优势核实、客户付费和交付依据复核、尽调访谈准备及已有判断更新。提供研究对象、可用材料、资料截止日、读者与本轮输出位置。只核已有材料时直接说明，不需要提供凭据。

例如“请用 `$investment-research` 根据随附的标段记录，判断目标团队能独立承接哪一段。只核现有材料，给我下次要向客户确认的问题。”

## 二、安装与调用

安装 [investment-research 完整技能目录](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/finance/investment-research)，保留 `SKILL.md`、`agents/`、`references/`、`LICENSE` 和 `NOTICE`。在 Codex 中可以发送：

```text
$skill-installer
请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/finance/investment-research 的完整技能包。
```

安装后的调用名为 `$investment-research`。已有本地试用包时先比较完整目录，保留个人修改，按已选宿主的安装或更新流程采用正式版本。

## 三、执行与交付

读取 [技能主指令](../SKILL.md)，先说明客户现在的替代方案，再核对团队能独立交付、验收和收费的部分。区分公司自述、独立证据、测算假设及实测，每项关键判断保留出处与支持范围。

小问题沿原稿更新，完整任务按适用文档规范先交大纲与本地 Markdown，再按需补证据索引、测算表或图示。复核是否把整包金额误当团队收入，是否区分报价和成交，以及缺口能否由下一份具体材料解决。新增信息只更新受影响的判断。

先交本地审阅稿，分享或公开发布沿本次授权核对对象与范围。研究结论与交易决定分别处理，技能不会替使用者执行交易。

## 四、相关能力

[通用调研 general-search](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/work/information/general-search) 用于复杂查源、资料比较和图文论证。[产品分析 product-analysis](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-analysis) 用于解释已有产品试用证据。按本次任务选择，无须为单项证据复核安装整个能力集合。

本包为指令技能，没有脚本或认证依赖。来源访问使用本机已有、获授权的对应工具，实际可读范围由来源与账号决定。[English](README.md)。
