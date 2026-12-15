# 小米Note

[English](README.md)

在电脑浏览器修改小米普通云笔记里的月度待办，或在独立「随手记」里追加和编辑正文。网页只监听本机回环地址，使用固定版本的第三方 [micloud-cli](https://github.com/ceynri/micloud-cli) 访问小米云。手机上的小米笔记使用同一账号并开启笔记同步后，通过小米云收取更新。 [小米云笔记说明](https://i.mi.com/guide/zh-CN/note/overview)

## 安装和启动

需要 Node.js 24 或更新版本。进入本目录，运行 `npm ci`。将 [配置示例](config.example.json) 复制为 `config.local.json`，然后运行 `npm run micloud -- login`。已有登录缓存可将本机位置填入 `cacheDir` 后复用。未填写时使用 `micloud-cli` 的默认位置。

填写 `schedule.id`、`schedule.title` 和 `schedule.month`，分别对应已有月度笔记的字符串 ID、完整标题和 `YYYY-MM` 月份。笔记正文用独立的 `MM/DD/YYYY` 日期行和普通复选框。若需要用标题找笔记，可以主动运行 `npm run micloud -- --json note search "笔记标题"`。这个查询会从上游读取笔记列表和摘要，并在本机筛选结果。

如需随手记，从小米笔记新建或选定一份独立的「随手记」，将它的字符串 ID 填入 `quickNoteId`。也可以用 `npm run micloud -- --json note create --title 随手记 --content "开始记录"` 新建一份。

运行 `npm start`，保持这个进程运行，在浏览器打开本机入口。可以在配置里调整端口，或通过环境变量 `XIAOMI_NOTES_CONFIG` 指定外部配置文件。相对的 `cacheDir` 以配置文件所在目录为基准。 [打开网页](http://127.0.0.1:43163/)

## 同步和验证

- 选择日期并输入标题即可新增待办。提交时会在月度笔记里补建缺少的日期段。也可以勾选、取消、逐项删除，或按天标记删除未勾选项。多天改动先暂存在同一个标签页，再点一次「提交全部到小米」
- 随手记支持追加带北京时间的记录和直接编辑已有正文。提交后会重新读取小米云确认保存。手机端改动可用网页的「刷新」读取
- 提交时会先检查小米云上的最新笔记。若检测到冲突，草稿保留供核对。小米云可能接受旧版本，写入前重读到提交之间仍有短暂的并行编辑窗口
- `npm test` 在环回地址使用模拟笔记，验证两份笔记各自的读写、冲突判断和回读。手机是否收到更新，请以手机上同一笔记的内容为准

笔记正文和账户缓存留在使用者环境。仓库可分发的是工具源码、依赖锁和空白配置。上游 npm 依赖采用 AGPL-3.0-only，许可证见其安装包。 [上游项目](https://github.com/ceynri/micloud-cli)
