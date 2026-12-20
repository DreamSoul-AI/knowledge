# Colab runtime access (colab)

**English** | [中文](README_zh.md)

Use `$colab` to run a script, work with a named Colab runtime, transfer files and check the result and the release of resources. Asking for an example or a plan requires no sign-in or cloud session.

## Install

Ask your agent to install the complete directory, preserving local changes:

```text
$skill-installer
Install the full skill from https://github.com/DreamSoul-AI/knowledge/tree/main/skills/google/colab.
```

Alternatively copy the entire `skills/colab` folder into the agent's skill directory. The [Google Colab CLI](https://github.com/googlecolab/google-colab-cli) is an external dependency. Use `colab --version` and `colab run --help` in Linux, macOS or your existing WSL2 distribution. If missing and installation is permitted, run `uv tool install google-colab-cli` in that environment. The command examples follow the [0.8.1 interface](https://pypi.org/project/google-colab-cli/0.8.1/). Check your installed version.

On Windows, use Python 3.9+ and replace `<SKILL_DIR>` with the installed directory. The [launcher](../scripts/colab_cli.py) calls `$HOME/.local/bin/colab` in Ubuntu unless `COLAB_WSL_DISTRO` selects another distribution. It assumes standard drive mounts. For custom layouts, run the CLI directly inside Linux.

```powershell
python "<SKILL_DIR>/scripts/colab_cli.py" run --help
```

## Use

Ask, for example, `$colab Prepare a CPU run for check.py. Show the commands only. Do not connect or upload.` Confirm the permitted code, data, device, cost and session lifetime before running remotely. Have the user complete any required sign-in in a trusted environment. Avoid plaintext credentials, blanket permissions and sending secrets to chat or the runtime. Verify the actual account in each environment.

For a script whose output goes to stdout, the following command starts a remote job and may consume compute units. On Windows replace the initial `colab` with the launcher shown above.

```text
colab run check.py --limit 5
```

Put CLI options before the script. The launcher passes subsequent arguments through, even `--output ./result.csv`. Resolve relative output paths against the actual remote working directory, which may differ from `/content`. Retrieve the file separately. For a notebook or files, use a named session and verify downloads before releasing it. After a timeout, check the original session and outputs before retrying. Only stop sessions you own and can release. Report any uncertainty about completion or cleanup.

The launcher has offline argument and diagnostic tests. Earlier field notes describe a Windows/WSL2 CPU run and a separate T4 CLI run. They do not establish live availability, reliable automatic cleanup or use of this revision in the cloud.

[Agent instructions](../SKILL.md) · [Setup and troubleshooting in Chinese](setup-and-troubleshooting.md)
