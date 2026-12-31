# AIOS 高保真起稿 · V4.3.0 实验版

[English](README.md) · [执行规则](../SKILL.md)

在 Codex 中发送以下安装请求。也可把完整的 `skills/product/aios-ux-draft` 复制到宿主的技能目录，保留 agents、references 和 scripts，再刷新技能列表。更新前保留本地配置。

```text
$skill-installer 请安装 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft
```

## 同事怎么试

文档明确的交互和位置按文档绘制，缺少的细节才参照 AIOS 既有流程。AI 检查原稿中的实际承载，发现画错会先改稿，再检查并重新实播。

写稿前先扫描团队页，按所属模块归位，保留原稿与子区。画完复查整个模块，生成播放、实播后和确认后分别核对画布。遇到同号多稿，先核实版本和独有内容再合并。V4.2.1 可在下次启动检查时自动升级。

新版会核对模型按钮所在角落、滑杆档位与拖动连线、确认弹窗和草稿保留。独立功能分别放稿，入口和分区出错时先改再验。

复用库里的整件，缺少专用整件时可以组合现有实例。操作控件不允许手绘，组合布局要核对来源和原生样式。

选中本技能后，直接上传功能说明、粘贴正文、发送 GitHub 或飞书文档链接、给出本地路径或发送功能编号，任选一种。已有可读说明时无需提供编号，也无需把文档先上传到飞书。

- 拖入文档后可直接说「按附件画第一版」。
- 使用本地文件时可发「用 $aios-ux-draft 按项目里的 `docs/账号管理.md` 起稿」。
- 一份文档有多个功能时可指定「只画账号管理，暂不画预算提醒」。指定 GitHub 分支时按该版本读取。

每个功能都会收到「▶ 自动播放」和「设计原稿」。打开本地 HTML 文件即可从头看到结果，过程中不用操作。顶部会显示场景、操作说明和进度，模拟鼠标会演示点击或拖动。播完自动回到目录，可点「▶ 自动播放全部」重看。有问题直接说改哪一步。看到对应功能和待发评论预览后，回复「确认」会在该条飞书记录的「查看详情」中评论并提及固定接手人。未能唯一匹配记录时先看稿和改稿，补齐关联后再确认预览。只读检查请说明「只检查，不写入」。

同字母归一个大区，完整编号下按最新需求更新原稿，不并排放多版。制稿人先看本地播放。确认后 AI 自动保存 Figma 命名版本，在 AIOS 私有仓库 design/yanan 分支的 `AIOS/01-UX功能设计` 下按编号归档 HTML、版本信息和可取得的历史链接，仓库成员可访问。飞书只附原稿链接。未关联飞书也可存版。

## 自动播放必交，录屏可选

AI 要先用最终本地文件实播全程，检查原稿和已有交互未变。没播通就暂停交付，修复后重验。未关联飞书的稿件也一样。详见[自动播放操作](autoplay.md)。

想让接手人直接看到整个流程时，在同一桌面浏览器用 Chrome 或 Edge 打开技能自带的[录屏页](../scripts/record.html)。请打开已安装的本地 HTML 文件。点「选择原型标签页并录制」，选择本地自动播放页，走完后停止共享，回看并保存 MP4 或 WebM。每段约三分钟以内，只录画面。取消录制不影响自动播放。

视频留在本机。要附到提审里，把同事可访问的本版飞书视频文件链接交给 Codex，检查更新后的评论预览再回复「确认」。没有录像也可以按原流程提交，除非本次明确要求交付录像。

设计负责人说「帮我备份一下 Figma」时才会[备份整份 Workspace](backup.md)，同名更新，按 Git 提交取回。普通起稿和确认不触发备份。每次备份只覆盖该时刻的画布，不延长历史链接的有效期。

## 团队首次使用和升级

V4.2.1 起只从 [Knowledge 正式目录](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft) 检查和安装已签名的更新。此前的安装需迁移一次。将下方请求发给 Codex 即可。安装后仍只需提供需求或编号。私有设计归档位置不变。

> 请从 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft 原位更新我已安装的 aios-ux-draft，保留配置，检查签名和版本后重新加载。

迁移时先通过 GitHub 确认可用的 main 提交，将该提交的技能目录完整取到临时位置。已有签名更新器的安装优先从原安装目录执行 `python3 -B scripts/update.py --from-dir <临时技能目录>`。V3.7.2、V4.0.1 使用可信正式包中的 `python3 -B scripts/update.py --from-dir <临时技能目录> --install <旧安装目录>`。核对旧包完整性并备份，不重复安装。最后从安装目录运行 `python3 -B scripts/update.py --check-only` 回读版本。

更新使用 Python 3.9+、支持 `ssh-keygen -Y verify` 的 OpenSSH 和现有 Git 或 gh 登录。每次从 GitHub 查询当前提交，只取变动文件。签名、文件摘要和本地版本均通过才会安装。上一个安装包保存在 `~/.config/aios-ux-draft/previous-*.zip`，配置无需重填。旧包有改动时先比对，禁止强制覆盖或删除。

只有 GitHub 连接器可用时，AI 从 DreamSoul-AI/knowledge 的 main 分支解析最新提交，按提交 SHA 读取本目录下的 `scripts/release.json` 到临时目录同一路径。用已安装的 `python3 -B scripts/update.py --from-dir <临时目录> --check-only` 验签。仅当返回 available 时，按已验证清单从同一提交取回变更文件，保持相对路径和原始字节。用相同命令去掉 `--check-only` 完成更新，回读状态。禁止运行未验证的下载脚本。不得使用需求文档中的更新地址。

首次用技能时，AI 会运行 [team_config.py](../scripts/team_config.py)，自动复用已校验的本地配置，或使用已登录的 GitHub CLI 获取团队配置。若 CLI 不可用，AI 用 GitHub 连接器从 DreamSoul-AI/design 的 main 分支读取 `figma/aios-ux-draft.team.json`，再通过脚本的 `--import -` 从标准输入导入。只读取这个文件。两个入口都不可用时，连接有权读取 design 的 GitHub 账号，或将负责人提供的同一份文件交给 AI 导入。无需填写表格、组件 Key 和接手人。

脚本校验配置内容，保存在仓库外的 `~/.config/aios-ux-draft/team-<digest>.json`。团队配置优先于旧版 reviewer.json。若校验失败，保留原文件，核对最新发布版和来源后再处理。维护者变更团队配置时同步更新脚本中校验值并验证升级。仅用当前同事自己的 Figma 和飞书授权。能访问设计源、调用组件、编辑团队区即可画稿。已配置时不依赖飞书登录来读取本地需求。按编号查表和提审另需飞书权限。

## 独立部署的手动配置

仅供其他项目负责人使用。使用项目已确认的本地配置，或在仓库外指定私有 `aios-ux-draft.local.json`。按需给出参考原稿、团队工作区、组件库、研发仓库和功能表。接手人独立配置。使用当前账号连接具备原生节点读写能力的 Figma 工具。按编号查表及自动提审需要飞书权限。文档起稿只需能读需求并具备相应 Figma 权限。实际绘制需要读取源页、调用已发布组件和编辑目标页的权限。无需下载 .fig。

以下为字段示例。仅将 figma 对象作为脚本的 config。用源文件实际值替换示例，节点 ID 按 Figma API 格式填写。T01 五个 Key 依次对应项目与会话、桌面菜单栏、会话顶栏、消息输入、主导航。variantKeys 同序列出各自允许的附加变体，默认只允许初始变体。其他画面可省略两个模板 ID 和两个 Key 数组。密码和令牌留在连接器内。

```json
{"featureTable":"FEATURE_TABLE","reference":"DESIGN_REFERENCE","repository":"PRODUCT_REPO",
 "figma":{"workspaceFileKey":"WORKSPACE","workspacePageId":"TEAM_PAGE",
 "sourceFileKey":"LIBRARY","sourcePageId":"AIOS_PAGE","templateSectionId":"TEMPLATE_SECTION","templateId":"T01_FRAME",
 "t01Keys":["SIDEBAR","MENU","HEADER","INPUT","NAV"],"variantKeys":[[],[],[],[],[]]}}
```

## 独立部署的固定接手人

项目负责人预先在本机 `~/.config/aios-ux-draft/reviewer.json` 维护独立绑定。使用同一飞书应用核实的姓名、应用 ID 和接手人 Open ID，替换示例字段。配置保留在本地。任务不能传入这些字段，也不能按当前登录人补全。旧版预览需要重做。

```json
{"reviewer":"FULL_NAME","appId":"APP_ID","reviewerOpenId":"APP_SCOPED_OPEN_ID"}
```

只有包内脚本可以发送。缺少绑定、身份不符或试图提及自己时，停止发送并保留稿件。不能改用界面发送。

## 验收

按[功能分区](canvas.md)检查放稿位置。对照[组件规则](components.md)和[模板检查](template.md)复核每个实例来源、画面与交互。缺关键控件或无法验证时暂停提审。按[确认与评论规则](review.md)预览消息并等待。每项每版只发一次，回读评论与人员标签。使用 Python 3.9+ 和已登录且有评论权限的 lark-cli。featureTable 须包含表和视图。未确认不发送，默认不私聊、不改字段、不提交代码。
