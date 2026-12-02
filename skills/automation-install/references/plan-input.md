# 安装计划的只读检查

用已回读并核定范围的清单准备 JSON，再用 Python 3 运行本包的 `scripts/plan_install.py INVENTORY.json`。脚本只读该文件并输出 JSON，不调用调度器。由操作者按 [安装流程](../SKILL.md) 用原生工具读取和应用。

## 一、输入

顶层给 `timezone`、`existing` 和 `requested`。所有周期都由调用方换到同一个业务时区。例子只展示星期一。

~~~json
{
  "timezone": "Asia/Shanghai",
  "existing": [
    {
      "id": "sync-existing",
      "scope": "workspace-sync/account-a/project-a/local-rules",
      "state": "active",
      "starts": [480],
      "duration": 20,
      "resources": ["project-a-write-window"],
      "writes": ["project-a/rules"]
    }
  ],
  "requested": [
    {
      "scope": "lexicon/account-a/project-a/lexicon",
      "starts": [480],
      "duration": 5,
      "slack": 30,
      "resources": ["project-a-write-window"],
      "writes": ["project-a/lexicon"]
    }
  ]
}
~~~

- `scope` 是已核定跨安装可重复使用的任务身份，同一角色、输入范围和产物用同一个值。候选列表按安装优先顺序给，每个身份只放一项。
- `writes` 是已核实的业务写入范围。重叠范围用同一个写入键；只在已确认分区独立时分开。没有业务写入时传空数组。依赖某份现成产物时，先选择定义允许的只读方式。
- `resources` 只放明确排他的资源键。同一台机器上互不争用的任务无需加共同键。
- `starts` 为周一零点起的分钟列表。例中的 480 是周一 08:00。日常或每隔固定时间运行的任务可展开为周内全部时刻。 `duration` 是估计占用分钟数。 `slack` 是新任务获准顺延的分钟数，所有重复时刻一起移动。
- 既有任务的 `state` 可用 `active`、`paused` 或 `unknown`。既有周期或时区无法可靠展开时，省略 `starts` 和 `duration`，共享排他资源的候选将留待复核。月度规则、特殊日和跨时区夏令时转折按实际宿主核对。

## 二、输出

`reuse` 和 `keep-paused` 保存既有任务标识。 `create` 给出建议时刻和顺延量，使用前核对宿主能表达此周期。 `writer-conflict` 表示目标已被另一条任务负责。 `needs-check` 表示既有状态或周期证据不足。 `no-slot` 表示在允许范围内没有时段。计划无论成功还是失败都不会改变现有调度。无时段或有冲突的条目不会占用新候选的范围，其余独立条目可照常规划。
