# 产品研究与洞察分析 product-usability-test

[English](README.md) · [技能指令](../SKILL.md)

给 Agent 已有的产品体验报告、操作记录或原始产物。它会解释产品在哪些条件下有价值、用户为什么绕开某个功能、设计选择带来哪些得失，并把证据与推断分开。适合分析已有体验资料。需要新样本时另行采集。

## 安装

把下列请求发给支持 Agent Skills 的助手。需要能访问 GitHub 并允许写入本地技能目录。

> 请从 https://github.com/DreamSoul-AI/knowledge 的 dev 分支安装 skills/product-usability-test 完整目录，保留 SKILL.md 和 references，核对引用文件是否齐全。

也可以把完整的 `product-usability-test` 目录放进客户端的技能目录，按客户端要求重新加载。无需额外脚本、账号配置或其他技能。

## 使用

附上材料或把示例路径换成可访问的目录。

> $product-usability-test 分析 ./体验资料 里的记录，解释产品的核心价值、使用门槛和未满足的需求。请用设计师能听懂的话写，并把最强的反例放在对应判断旁。

> $product-usability-test 根据新增记录复查之前的研究，结合 ./Product.md 说明哪些结论会改变我们的设计选择。把报告写到 ./研究报告.md。

对比自有产品时可复制[背景模板](Product.template.md)到自己的项目。只研究目标产品时可跳过。未指定保存位置且项目无约定时，直接在对话里交付综合报告。

批量分析由 Agent 根据可用工具检索、抽查和核验。可读取的材料、写入权限与历史索引决定能否继续上次研究。模拟试用可以揭示问题，不能用来估算真实市场比例。
