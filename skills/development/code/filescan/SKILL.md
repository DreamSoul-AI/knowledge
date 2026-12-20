---
name: filescan
description: 用 FileScan 把现有仓库的文件及受支持源码结构整理为节点表、关系表和可回查的源码位置。用于代码架构分析与代码结构分析的共同取证，也用于改造设计中的现状依赖和迁移影响核对。
---

# FileScan 源码扫描 filescan

先从任务确定要回查的入口、符号和实现目录，选定源码版本或工作树快照。记录扫描根、语言后端、实际范围、跳过项和输出目录。用同一根目录查询，输出放到扫描范围外。源码和范围一致时复用已有两表。目标文件或后端变化时重新核对或重新扫描受影响范围。

## 取表和查询

先检查项目环境中实际可用的 FileScan CLI 和子命令。已有同版两表时可以直接读表。缺少可用 CLI 或语言覆盖时，用项目原生解析工具或源码完成有证据的部分，说明未核实范围。模式、参数及覆盖状态见[工具说明](https://github.com/DreamSoul-AI/filescan/blob/746aff8bb5db82a5d53f0c025b33bcaeb431d0ed/README_zh.md)为准。

- 只要目录、文件和包含关系，直接查看目录或用 `filescan scan ROOT -o OUT/files` 保存文件系统表。
- Python 代码结构用 `filescan scan ROOT --ast-only -o OUT/symbols`。扫描结束后核对实际纳入的文件和关键定义。
- 多语言从源码扫描时，用 `filescan capture-meta-ast ROOT --inputs INPUTS --executable EXE -o OUT/symbols` 启动已准用的固定 Meta AST。已有兼容图时用 `filescan import-meta-ast ROOT --inputs INPUTS --graph GRAPH -o OUT/symbols`，有真实同轮证据时加 `--run-evidence RECORD`。部分覆盖、未核实来源和不支持项按回执说明，关系缺失时按需回查源码或使用项目原生工具。
- 用 `filescan search ROOT QUERY --nodes OUT/symbols_nodes.csv --edges OUT/symbols_edges.csv` 回查关键点。Meta AST 结果同时传入 `--coverage OUT/symbols_coverage.json`。CLI 先用短名或源码中的文字查找，再从节点表的限定名称、文件和行号区分同名符号。完整限定名可能没有文本命中。缺少关系边时继续回源码核实。沿节点的 `module_path` 与行号打开源码，沿关系表的 `source`、`target` 找端点，再核调用方、导入绑定、配置与注册。文本命中和未解析的动态关系按实际证据标注。

## 把证据用到分析和设计

- 完整代码分析时，给 `code-analysis` 两份稿共享同一批节点表、关系表和源码版本。架构稿用表定位关键组件，再用源码和运行证据解释职责、状态及正常和失败交接。结构稿用表和源码说明文件职责、符号、入口、依赖及变更影响。关键判断就近给源码位置，分别说明 AST 候选、源码核实及实测。
- 给 `code-design` 做现有系统改造时，若拟调整模块、公开入口、跨组件依赖、源码位置或打包资源，用 FileScan 查实际边界和调用方。配置注册、运行时装配、包元数据和资源路径继续核源码和配置。目标职责及取舍由设计要求、约束和验收推导。
- 新项目的概念设计、没有现有源码的方案讨论，以及直接读少量相关文件就能核实的局部修改，可省去扫描。已有输出能回答问题时直接复用。
