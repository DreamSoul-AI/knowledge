# 飞书评论审阅与回复

[English](README.md) · [技能入口](../SKILL.md)

读取指定文档及完整评论串，结合当前正文与证据回答问题，交付草稿或在明确授权内原位回复。与采集能力互补，评论提及任务不自动授权执行。

## 依赖与安装

从`skills/lark/lark-comment-review`安装完整叶包，宿主目录稳定标识为`lark-comment-review`。本地校验器使用Python 3.9+标准库；飞书访问复用已有lark-cli和适用的lark-doc、lark-drive、lark-shared，不在本包内重复分发。代表用户操作显式指定用户身份，按相应技能核实际身份、目标与授权。


优先使用已核实、固定正式发布版本的分类主源完整包。评估未发布候选时，先读取本次实际交付的审阅检出及[接收记录](<https://github.com/DreamSoul-AI/knowledge/blob/767926b22f26b8a209d5bfed65ed5a78afea309e/docs/%E5%BC%80%E5%8F%91%E8%AE%B0%E5%BD%95%20Development%20Record/2026-12-23%20%E9%A3%9E%E4%B9%A6%E8%AF%84%E8%AE%BA%E5%AE%A1%E9%98%85%E6%8E%A5%E6%94%B6%E5%80%99%E9%80%89.md>)，不拼猜main安装URL。确已授权本地试用时，可向现有安装器提供完整叶包，例如：

```text
$skill-installer
请从 <审阅检出>/skills/lark/lark-comment-review 安装完整本地包，稳定ID为lark-comment-review。先预览与现有安装的差异，应用时保留本地修改。
```

将占位符替换为本次实际交付的审阅检出，先预览差异并保留本地修改；该示例不是源审阅时的安装授权。源码审阅、安装、宿主发现及实际调用分别核对。

## 使用与边界

按指定文档、评论作者和状态读取；评论列表与串内回复分别拉全分页。先交草稿或依明确授权回复，草稿绑定当前上下文。发布前查重，未知回执先查结果，成功后逐条回读。查看[分页与恢复](recovery.md)及[本地状态辅助脚本](../scripts/review_state.py)。脚本不含远端写入器，也不自动判断语义正确性。

跨文档收集使用[评论采集入口](collection.md)与 `scripts/collect_comments.py`：配置账号、获准文档及可选回复更新时间窗，保存完整评论／回复分页、串上下文、前后差分与逐文档成功快照。失败只保留上次成功结果，`--retry-failed` 恢复同一轮失败文档；正常重读用于刷新变化。Agent 逐串判读责任后交现有 todo-collection，未返回项保留为待核观察。本程序仅调用已有 lark-cli 的只读接口。

## 验证

在包根运行：

```text
python -B -m unittest discover -s tests -v
```

合成测试、真实API只读分页、历史快照回放与业务写入分别留证据；本地测试不等于宿主自动发现、回复准确率或真实网络故障验证。本包不配置定时、全域扫描或自动派工。

## 后置自动转对话

采集与审阅已可用，自动转对话适配不随之就绪。先按[实际接入核查与恢复方法](conversation-handoff.md)定位原应用、目标许可与实际接收接口；原型已有队列桥，接续时补获准来源到目标的路由和实际接收回读，排队成功先记queued；路由未定时保留本地交接。
