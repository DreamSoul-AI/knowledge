# 对话维护 conversation-maintenance

[English](README.md) | **中文**

核对指定对话的环境、历史关联及展示挂载。只检查时给候选与保留依据；执行只处理本轮已批准的对象和动作。周期维护可跨已配置工作区检查侧栏位置，通过 conversation-management 执行原生移动；管理技能负责位置操作规则。项目重分配仍须单独核明确范围。

从 [Knowledge 的 conversation-maintenance](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/conversation-maintenance) 安装完整技能包。启动方式与操作边界见 [技能正文](../SKILL.md)。工具缺失时说明可查结果与具体待执行项。

需要每日对话维护时，从 [定时定义](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-conversation-maintenance) 取得提示词和配置示例。默认仅检查且停用，范围和调度由使用者配置。

持久子对话与运行角色列表分开核。先发现当前宿主的精确读/删接口，再按实际授权与依赖处理；当前权限声明、创建来源和真实策略/OS拒绝分别判断。示例不使缺失接口变为可用，也不用于绕过拒绝。见[原生适配](native-adapters.md)。

见[侧栏周期维护](sidebar-maintenance.md)：按已确认用途或暂停/恢复决定及有效授权移动，不凭idle搬动；保护更新的手动位置，调用前记录待定动作，未知返回先回读，核非目标顺序。移位不停止/恢复业务，不系统归档，不改变cwd/Git/权限。原生侧栏覆盖不足则保留候选。
