# Antigravity 技能接入

新增 [antigravity-setup](../../skills/antigravity-setup/SKILL.md) 与 [antigravity-cli](../../skills/antigravity-cli/SKILL.md)。前者维护 App/CLI 安装发现、Windows 路径、登录与 MCP 配置验收，后者维护 CLI 新建、指定 ID 接续、已采用桌面桥接的交办与结果回读。两包各自可采用，只在另一包已存在时交接，不强制双装。

操作沿当前实际宿主和工具 schema：active-writer 冲突不抢锁，已支持 queue 时对同一已授权目标投递一次；共享文件要核双方实际读取内容。安装端区分 App 与 IDE 的 MCP 入口，先刷新单服务。Auto 对 MCP 默认 Ask，显式规则按 Deny、Ask、Allow 优先级判定；Turbo 不用于绕过拒绝。WindowsApps 的 Codex 动态定位并核实际命令与目标能力，不硬编码版本。

同 ID CLI 两轮、桌面桥接文字送达、独立 stdio 探活、桌面原 ID、嵌套沙箱和干净机安装分别记录，未验能力不作为可用承诺。未附带个人桥接脚本、凭据、配置或真实会话记录。验证范围见 [运行记录](../运行记录%20Run%20Record/2026-12-11%20Antigravity%20技能验收.md)。
