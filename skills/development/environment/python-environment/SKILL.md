---
name: python-environment
description: Inspect, prepare and troubleshoot Python project environments, including interpreter identity, dependency consistency and native-runtime failures. Use for environment setup or diagnosis; respect the project's manager and existing environment, and keep diagnosis separate from repair.
---

# Python 环境管理与排障 python-environment

Find the interpreter and dependencies that the target command actually uses,
then run the relevant check. Diagnosis can identify a repair; making it takes
setup or repair authorization.

## Find the target environment

1. Read repository rules, Python version markers, dependency files, lockfiles
   and existing environment declarations. Use the supplied project path,
   interpreter, requirements and target command when given.
2. Check the target's OS, working directory, launcher and applicable dependency
   groups. Verify `sys.executable`, `sys.prefix`, `sys.base_prefix` and relevant
   import locations. A matching version or shell prompt is only a clue.
3. Reuse a suitable environment. Check the actual shell, IDE, kernel or job
   context. A direct Python path may still need the manager's native runtime.
   Separate blocking gaps from optional and unrelated package findings.

## Prepare or recover only what the target needs

- Follow the declared manager. If setup needs a new environment and the project
  has no declared manager, use an isolated one. Keep shared/base environments
  read-only unless the user requests changes there.
- Bind pip to the confirmed interpreter with its absolute path and `-m pip`,
  or use the declared manager targeting that environment. Inspect requirements
  first, including source URLs, hashes, editable installs and build hooks.
- Keep pins, hashes and the full lock/sync contract. `uv run` can write files
  and sync dependencies, and `uv sync` can remove packages. For diagnosis use
  read-only checks. Avoid alternating Conda and pip repairs.
- Name the blocking evidence, smallest sufficient change and validation before
  mutating. Leave working packages and optional extras alone. Preserve a broken
  environment and user files; use a separate allowed recovery path or ask
  before replacing it. Check the actual outcome after a failed install.
- System Python, global PATH, execution policy, IDE defaults and large downloads
  require corresponding scope. Keep private index credentials out of commands
  and logs.

## Verify and hand off

Run the actual target with the selected interpreter and cwd. Use the project's
source-layout and test entry points. Check dependency metadata when useful;
`pip check` alone cannot prove imports or runtime work. Isolate suspect native
imports in bounded processes and compare launch contexts only to test a cause.
Keep validation output separate from business data.

Report the environment and manager, copyable command and cwd, actual changes,
observed result and remaining limits. Separate a verified run, diagnosis only
and execution blocked. Label a proposed fix when it has not been run.

Read [environment operations](references/environment-operations.md) for read-only
commands, manager side effects, failure isolation and repair checks.
The [English guide](references/README.md) and [中文教程](references/README_zh.md)
give optional setup and IDE examples. Use the current project's declarations.
