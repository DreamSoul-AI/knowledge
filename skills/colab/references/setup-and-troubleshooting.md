# 安装与排错

[返回技能](../SKILL.md) · [中文指南](README_zh.md) · [English guide](README.md)

## 选定环境

本包提供[终端启动器](../scripts/colab_cli.py)。外部依赖与命令参数参考 [Colab CLI 仓库](https://github.com/googlecolab/google-colab-cli)和 [0.8.1 使用说明](https://pypi.org/project/google-colab-cli/0.8.1/)。其他版本先看实际帮助。安装技能不会安装 CLI、改变账户或分配算力。

在 Linux、macOS 或既有 WSL2 发行版中检查 `colab --version` 和 `colab run --help`。缺少 CLI 且允许联网安装时，可在有 `uv` 的目标环境执行 `uv tool install google-colab-cli`。需要复现指定版本时按项目环境约定指定版本。不要自动升级其他任务共用的工具。

Windows 用本机 Python 3.9 或以上运行脚本。这里的 `<SKILL_DIR>` 指已安装的完整目录，先换为实际位置。默认使用 Ubuntu，`COLAB_WSL_DISTRO` 可在当前进程中指定其他已配置的发行版。在该发行版内检查 `$HOME/.local/bin/colab` 确实指向目标 CLI。自定义安装位置或挂载布局可直接在相应 Linux 环境里调用 CLI。

```powershell
python "<SKILL_DIR>/scripts/colab_cli.py" --version
python "<SKILL_DIR>/scripts/colab_cli.py" run --help
```

## 把本机路径和远端参数分开

启动器按标准 WSL 驱动器挂载规则转换本地盘符路径。从 Windows 调用时，给含空格的路径加引号。相对本地路径按当前目录解析，显式 Linux 绝对路径保持原样。UNC 共享请先确认已有可访问的挂载点，再用 Linux 路径。

| 命令 | Windows 转换位置 |
| --- | --- |
| 全局选项 | 子命令前的 `--config`、`--client-oauth-config` 或 `-c` |
| `run` | 第一个脚本参数。其后的每个值均原样传给 CLI |
| `upload`、`download` | 分别只转第一个本机来源、第二个本机目标 |
| `exec`、`repl` | `exec -f` 或 `--file`，两者支持的 `--output-image` |
| `install`、`log`、`ssh` | 对应的 `-r` 或 `--requirements`、`-o` 或 `--output`、`-i` 或 `--identity` |

额外选项按当前 CLI 帮助核对。遇到启动器无法确定参数位置的选项，后面的路径可能原样传递，改用明确的 Linux 路径。`ssh --` 后的命令原样交给目标。启动器直接继承标准输入、输出和错误流，代理提示也会保留，勿将整段日志无筛选地转发。

## 身份与数据

- 无现成登录时，先核对当前环境的凭据后端和要求的权限。由本人在可信终端或浏览器完成允许的授权，不向对话粘贴授权码、令牌或密钥。无头任务遇交互提示应暂停相应动作，不反复重试。
- 明文存储会使能读到文件的其他主体接触凭据。优先使用受保护的凭据后端；后端缺失时不自动切换到明文、扩大授权范围或退出已有账户。`auth` 向远端授权和挂载 Drive 涉及额外访问范围，应分别核对用途与授权。
- 多任务可按 CLI 帮助使用不同的 `--config` 路径管理本地状态；不要由此推断已隔离平台账号或云端资源。两个宿主使用同一技能版本也需要分别核对实际身份与会话。

## 失败与接续

命令不存在时核对发行版、执行身份、Python 和 CLI 位置。设备申请失败时先看原始错误、请求参数、允许的设备或费用条件，勿按单一状态码推定原因。需要明示的设备参数应放在 `run` 的脚本名之前。

若已经提交后断开，记下本次可核对的会话标识、脚本和目标输出。沿原环境核对服务端状态与可取回的产物。确认是否已执行、是否仍占资源以及重复执行的影响之后，再决定接续、回收或重新运行。结果与释放分别记录。
