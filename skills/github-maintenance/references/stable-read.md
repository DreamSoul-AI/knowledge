# 稳定读取与断点

`maintenance_scan.py` 为 GitHub 维护提供显式范围的只读采集入口。它与 `github-summary` 的本地经验来源接收脚本职责不同，也不会运行 `sync-and-scan.cjs` 的 Git fetch、快进或镜像下载。配置和运行结果由采用者保存在其已确认位置，技能包不携带个人配置或生产回执。

## 运行

依赖 Python 3.10+、已登录的 GitHub CLI 和目标仓库读取权限。仅使用 Python 标准库。先核实际登录身份，配置采用者自己确认的仓库及稳定数字 ID，不默认扫描整个组织。

```json
{
  "scope": "my-approved-maintenance-scope",
  "expected_login": "YOUR_GITHUB_LOGIN",
  "repositories": [
    {"full_name": "OWNER/REPOSITORY", "github_id": 123456789}
  ],
  "excluded_repos": [],
  "paused_objects": [],
  "max_pages": 100
}
```

从技能目录执行；路径和时间均由本轮实际配置提供：

```sh
python scripts/maintenance_scan.py --config CONFIG.json --output TASK_OUTPUT --cutoff 2027-01-01T08:00:00+08:00 --previous-receipt PREVIOUS.json
```

首次确实没有可信回执时，用 `--since ISO_WITH_TIMEZONE` 替代 `--previous-receipt`。初始化只覆盖声明的窗口，不代表完整历史。后续沿同一输出目录接续，不重新初始化。离线测试可额外传 `--fixture ROUTES.json`；fixture 只有 JSON 响应，不加载或执行代码。

## 原断点与接续

旧回执的 `repositories` 按 `full_name` 与 `github_id` 核对，逐类导入：

| 类别 | 原字段 |
| --- | --- |
| 当前状态 | successful_status_until_utc |
| Issue 及其评论 | successful_issue_until_utc |
| 默认分支提交活动 | successful_push_until_utc |
| 仓级 PR review 评论 | successful_pr_review_comment_until_utc |

原文件只读保留。范围外仓库不导入；范围内缺 ID、缺类别或时间不合法不能用空值重置。输出保存范围、排除及暂停条件和成功缓存；同一输出不能静默收缩仓库或改换身份。改范围应显式迁移或创建独立验证轮次，保留原接续依据。

`paused_objects` 使用 `OWNER/REPOSITORY:pr:123`、`OWNER/REPOSITORY:issue:123` 或 `OWNER/REPOSITORY:branch:BRANCH_NAME` 这样的精确对象键。暂停对象仍可只读列出，但判读保留。排除仓库不能同时出现在本轮读取名单内，大小写差异不会绕过排除。

同范围、同截止复跑复用成功 GET，仅补失败页面或详情。新窗口从成功类别断点接续，缓存不跨窗口冒充新观察。身份预检与业务读取、缓存命中分别计数。读取失败和晚于截止的更新保留待补，不把当前快照倒填成截止时的历史。默认分支提交不是组织全部分支活动，仓级 review 评论也不是逐 PR 的审批结果。

fixture 与真实 GET 的状态不能混用。回执中 `reported_at` 表示本轮生成时间，`source_observations` 和 `endpoint_observations` 保留每个来源的真实成功读取时间；缓存命中不刷新这个时间。旧缓存缺少来源时刻时明确为未知，不从本轮时间补造。

## 结果与限制

`state.json` 是本地接续依据，`receipt.json` 和 `summary.json` 提供逐仓类别、逐对象版本、缺口及只读请求计数。运行锁覆盖本轮状态写入，写入使用同目录临时文件、原子替换和有限占用重试。输出目录须为独立、受控的本地目录；不承诺网络文件系统、锁别名或不合作编辑器的跨宿主事务。

脚本固定 GitHub API 主机并仅发 GET，`github_writes` 为零。不提供生产 mutation 后端；随包 runtime 的动作 journal 仍只接受离线假后端，用于验证未知结果不得重发。实际 merge/rename/delete/close 必须沿当前授权、精确版本、在用工作树、接收及恢复证明单独实施。读取完整不等于可以清理，缺验收证据的对象保持未核实。

此入口不改变计划、时区、频率或启停。采用时先从已有成功回执复制一个有界子集做真实只读与原样复跑验收，再由原维护对话接入实际调用；代码提交、dev 集成、main 发布、本机安装、自然定时运行分别报告。

## 验证

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
```

测试覆盖错误分类、有限重试、真实跨进程锁、动作假后端未知续读、范围一致性、旧断点导入、部分失败与接续。测试不重放真实清理动作。
