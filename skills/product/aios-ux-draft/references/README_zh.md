# AIOS 高保真起稿 · V3.4 实验版

[English](README.md) · [执行规则](../SKILL.md)

在 Codex 中发送以下安装请求。也可把完整的 `skills/product/aios-ux-draft` 复制到宿主的技能目录，保留 agents、references 和 scripts，再刷新技能列表。更新前保留本地配置。

```text
$skill-installer 请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft
```

## 同事怎么试

在已接入的项目中选择本技能，发送一个功能编号（例如 `M02`）或一份功能文档。首次也可发送 `$aios-ux-draft 按附件画首稿`。打开返回的 Figma 画板链接，核对入口和关键操作。走一遍流程后回复「确认」，AI 就在对应功能「查看详情」的评论里 @ 配置的设计负责人，附上进展和画板链接。有问题直接说哪一步，改完重新确认。要求只看已有稿时，明确说“只检查，不写入”。

## 项目负责人一次配置

公开包不含团队地址和授权。使用项目已确认的本地配置，或在仓库外指定私有 `aios-ux-draft.local.json`。按需给出功能表、参考原稿、团队工作区、组件库、研发仓库和接手人。使用当前账号连接具备原生节点读写能力的 Figma 工具。按编号起稿需要读功能表，实际绘制需要读取源页、调用已发布组件和编辑目标页的权限。无需下载 .fig。

以下为字段示例。仅将 figma 对象作为脚本的 config。用源文件实际值替换示例，节点 ID 按 Figma API 格式填写。T01 五个 Key 依次对应项目与会话、桌面菜单栏、会话顶栏、消息输入、主导航。variantKeys 同序列出各自允许的附加变体，默认只允许初始变体。其他画面可省略两个模板 ID 和两个 Key 数组。密码和令牌留在连接器内。

```json
{"featureTable":"FEATURE_TABLE","reference":"DESIGN_REFERENCE","repository":"PRODUCT_REPO",
 "figma":{"workspaceFileKey":"WORKSPACE","workspacePageId":"TEAM_PAGE",
 "sourceFileKey":"LIBRARY","sourcePageId":"AIOS_PAGE","templateSectionId":"TEMPLATE_SECTION","templateId":"T01_FRAME",
 "t01Keys":["SIDEBAR","MENU","HEADER","INPUT","NAV"],"variantKeys":[[],[],[],[],[]]}}
```

## 固定接手人

项目负责人预先在本机 `~/.config/aios-ux-draft/reviewer.json` 维护独立绑定。使用同一飞书应用核实的姓名、应用 ID 和接手人 Open ID，替换示例字段。配置保留在本地。任务不能传入这些字段，也不能按当前登录人补全。旧版预览需要重做。

```json
{"reviewer":"FULL_NAME","appId":"APP_ID","reviewerOpenId":"APP_SCOPED_OPEN_ID"}
```

只有包内脚本可以发送。缺少绑定、身份不符或试图提及自己时，停止发送并保留稿件。不能改用界面发送。

## 验收

按[功能分区](canvas.md)检查放稿位置。对照[组件规则](components.md)和[模板检查](template.md)复核每个实例来源、画面与交互。缺关键控件或无法验证时暂停提审。按[确认与评论规则](review.md)预览消息并等待。每项每版只发一次，回读评论与人员标签。使用 Python 3.9+ 和已登录且有评论权限的 lark-cli。featureTable 须包含表和视图。未确认不发送，默认不私聊、不改字段、不提交代码。
