# 运行记录与只读计划

先沿现有总结/运行记录保留本轮截止、来源、原事项ID及外部对象，不额外建业务清单。对于多分支、外部结果不明或立即停工的批次，可将这份记录的必要字段投影成显式JSON，交给只读计划助手检查。

```json
{
  "run_id": "the-existing-round-id",
  "scope": {"cutoff": "2026-01-01T20:00:00+08:00", "sources": ["confirmed-source-reference"]},
  "stop_requested": false,
  "items": [
    {"id":"original-summary-id","kind":"summary","state":"verified","evidence":["actual-readback-reference"]},
    {"id":"existing-cloud-object","kind":"sync","state":"unknown","external":true,"attempted":true,"authorized":true},
    {"id":"message-for-object","kind":"message","state":"pending","depends_on":["existing-cloud-object"],"authorized":true},
    {"id":"existing-handoff","kind":"handoff","state":"pending","depends_on":["original-summary-id"],"authorized":true}
  ]
}
```

从安装的技能目录执行：

```text
python scripts/plan_wrap_up.py path/to/explicit-manifest.json
python -m unittest discover -s scripts -p test_plan_wrap_up.py -v
```

这不是平台执行器。JSON由Agent从已核事实整理，`authorized`只是原授权的记录，不产生授权。脚本不联网、不启动命令、不读引用文件、不写基线或任务库，只向stdout输出建议。

`kind`为summary/log/sync/message/handoff/runtime/git；`state`为pending/verified/skipped/failed/unknown。verified要有真实回读入口，skipped要说明本次不必做的理由。`depends_on`只列真实依赖，不能把一份云文档失败扩成所有分支停摆。相同ID、丢失依赖和环都报错，不静默略过。

- `reuse`：沿真实回执复用，不重复发留言、上传或合并
- `read_back`：外部操作已尝试、失败或结果不明，先核实际对象，不能直接重试
- `run`：可交既有技能按原授权执行，完成后仍须实际回读
- `blocked`：依赖未证或运行归属不明，保留原因，不越界停止共享服务
- `needs_authorization`：现有授权不足，只挂这项
- `preserve`：立即停工时保全未启动分支，`essential_tail`仅由用户已授权的必要短尾项设定
- `inspect`：本地失败/未知需查证，不能靠重复执行掩盖

`stop_requested`时优先返回runtime检查，但只有`owned_this_round=true`且有原授权才建议执行停止，不能从程序名猜归属。`complete=true`只说明清单内各项有核验回执或合理跳过，不证明清单完整、链接真实可读或平台结果已发生，语义独立查漏仍由Agent负责。
