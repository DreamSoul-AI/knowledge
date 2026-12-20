# Colab 运行时调用 colab

[English](README.md) | **中文**

用 `$colab` 远程运行脚本、操作指定会话、传输文件，并核对结果和资源释放情况。只需示例或计划时，无需登录或开机。

## 安装

请 Agent 安装完整目录并保留已有本地修改。

```text
$skill-installer
请从 https://github.com/DreamSoul-AI/knowledge/tree/main/skills/colab 安装完整技能包。
```

也可把整个 `skills/colab` 目录复制到宿主的技能目录。[Google Colab CLI](https://github.com/googlecolab/google-colab-cli) 需单独准备。在 Linux、macOS 或已有 WSL2 发行版内用 `colab --version` 和 `colab run --help` 检查。缺少 CLI 且允许安装时，在该环境执行 `uv tool install google-colab-cli`。示例参考 [0.8.1 命令说明](https://pypi.org/project/google-colab-cli/0.8.1/)，以实际版本为准。

Windows 使用 Python 3.9 或以上版本，把 `<SKILL_DIR>` 换为安装目录。[启动器](../scripts/colab_cli.py) 默认调用 Ubuntu 内的 `$HOME/.local/bin/colab`，可用 `COLAB_WSL_DISTRO` 指定其他发行版。默认按标准驱动器挂载规则处理路径，自定义布局可直接在 Linux 内调用 CLI。

```powershell
python "<SKILL_DIR>/scripts/colab_cli.py" run --help
```

## 使用

可先说「`$colab` 请准备在 CPU 上运行 check.py 的命令，只展示，不连接、不上传」。实际运行前核对可外发的代码、数据、设备、费用和会话保留要求。首次授权由本人在受信环境完成，避免明文凭据、一次性放开所有权限或将密钥发到对话和远端。每个环境分别核对实际身份。

仅需标准输出时可用下例。执行会发起远程任务，可能消耗计算单元。Windows 将开头的 `colab` 换为上面的启动器调用。

```text
colab run check.py --limit 5
```

CLI 选项放在脚本名之前。后续参数原样传递，包含 `--output ./result.csv`。相对输出路径以实际远端工作目录为准，先核对位置，勿假定为 `/content`。远端文件仍需取回。操作 Notebook 或回收文件时使用命名会话，释放前先核下载结果。超时后先查原会话和产物，避免重复提交。只停止本任务有权释放的会话，结果或释放状态不确定时明确告知。

当前启动器做过离线参数和诊断检查。此前现场记录写有 Windows 经 WSL2 跑 CPU，以及单独通过 CLI 跑 T4 的情况。其他设备能否分配、自动清理是否可靠、当前版本在云端的运行表现仍需另验。

[技能入口](../SKILL.md) · [安装与排错](setup-and-troubleshooting.md)
