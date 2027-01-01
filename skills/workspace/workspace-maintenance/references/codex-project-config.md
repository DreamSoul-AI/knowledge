# Codex项目配置维护

工作区环境更新按本轮已选择的范围分三层：模板和AGENTS规则、Knowledge完整技能、客户端项目配置。本参考负责第三层，资料工作区和研发仓库均适用，不依赖个人盘符或固定权限组合。

## 一、找到已有选择

从USER指向的个人配置、本次明确要求和现有采用回执确定实际项目、`.codex/config.toml`及已选择的字段／值。配置来源与预算选择分别核对；共享模板只放可选匿名示例，不复制本人整份有效配置。没有个人选择时先只读检查，不能把某位使用者的完全访问组合变成所有人的默认。

本参考处理`sandbox_mode`、`approval_policy`、`approvals_reviewer`三个已确认的项目权限字段；维护其他字段仍按其原来源和本次授权，不全盘覆盖TOML，也不顺带启用MCP、改全局／trust或凭据。规则预算的检查交[原规则链检查器](codex-agents-budget.md)，预算调整由该参考中的独立程序按已确认策略执行，不与权限三字段混写。

## 二、程序化只读核对

需要Python 3.11及以上，仅使用标准库。完整技能目录下：

```sh
# 检查已选择项目的TOML及个人配置Git边界，不假定某个权限值。
python -B -X utf8 scripts/check_codex_config.py --root /path/to/project --require-local

# 已有明确个人选择时传入对应值；这些是示例，不是通用默认。
python -B -X utf8 scripts/check_codex_config.py --root /path/to/project --require-local --expected sandbox_mode=workspace-write --expected approval_policy=on-request
```

可重复`--root`批量核明确选择的项目，只有采用同一profile时才共用expected值；不同项目有不同选择时分别调用。也可导入脚本调用`inspect_config(root, expected=..., require_local=...)`。JSON仅输出三项相关字段和核对结果，不输出模型、认证、其他TOML内容或凭据。

退出码0表示已选范围核对无差异；1表示缺文件、profile差异或选定Git边界不符合；2表示解析／读取／Git核对失败、实际结果未知。没有expected时只做语法及观察，不意味着完整用户profile已确认；有效组合和客户端支持仍由来源说明确认。

检查器核对顶层键，放到其他表下不能充当顶层已设置；重复键／非法TOML不报通过。`--require-local`适用于个人配置，核精确忽略且未跟踪。已有明确共享有效配置的项目另按其共享范围判断，不擅自移除跟踪；普通文件夹没有Git时无需造Git忽略系统。

## 三、差量采用与结果回读

检查模式到预览即停；本程序没有写入、权限切换、reload或部署开关。本轮确有配置更新授权时，由既有采用流程处理程序指出的差量：写前核最新文件及原profile，只合并已选顶层字段，保留其他设置、注释、已有环境和他人修改；写后用同一程序回读。不因某项缺失就套整份示例或复制全局配置，冲突只挂起该项目。

配置文件已就绪、Custom选项可见、用户实际选中、宿主本回合采用及真实审核决定分别记录。文件值不能补成宿主未提供的权限值。普通后续回合／既有刷新说明按各客户端用法处理，不创造“工具重读文件即可切换权限”的能力，也不主动重做已停止的权限实验。出现真实拒绝时保留请求与结果，按原规则处理，不扩大权限重试。

共享采用可从现有Workspace的[项目配置教程](https://github.com/DreamSoul-AI/workspace/blob/main/%E8%B5%84%E6%96%99/%E6%95%99%E7%A8%8B%E5%92%8C%E5%B7%A5%E5%85%B7/Codex%20%E9%A1%B9%E7%9B%AE%E6%9D%83%E9%99%90%E9%85%8D%E7%BD%AE.md)进入，按使用者自己的选择采用；示例和有效配置分别管理。定时只沿原任务，本参考不创建、改时刻或启用任务。
