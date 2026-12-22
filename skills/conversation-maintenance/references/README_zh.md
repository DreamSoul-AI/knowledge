# 对话维护 conversation-maintenance

[English](README.md) | **中文**

核对指定对话的环境、历史关联及展示挂载。只检查时给候选与保留依据；执行只处理本轮已批准的对象和动作。整理分区、排序或项目归属使用 conversation-management。

从 [Knowledge 的 conversation-maintenance](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/conversation-maintenance) 安装完整技能包。启动方式与操作边界见 [技能正文](../SKILL.md)。工具缺失时说明可查结果与具体待执行项。

需要每日对话维护时，从 [定时定义](https://github.com/DreamSoul-AI/knowledge/tree/main/automations/scheduled-conversation-maintenance) 取得提示词和配置示例。默认仅检查且停用，范围和调度由使用者配置。

持久子对话与运行角色列表分开核。先发现当前宿主的精确读/删接口，再按实际授权与依赖处理；当前权限声明、创建来源和真实策略/OS拒绝分别判断。示例不使缺失接口变为可用，也不用于绕过拒绝。见[原生适配](native-adapters.md)。
