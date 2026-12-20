# Grok Build (`grok-build`)

**English** | [中文](README_zh.md)

Delegate bounded tasks to the standalone Grok Build CLI (`grok`, including the transitional `cursor-agent` / `cursor-agent.cmd` entry merged from the former `cursor` skill), resume sessions in place, and verify real outputs from Codex, Antigravity, or other hosts.

For Bot sessions and messages, use `grok-bot`.

## When to Use

- Delegating code reviews, design comparisons, isolated implementations, or pure-worker CLI batches to Grok Build / Cursor Agent
- Resuming an existing Grok Build session and verifying exit status, structured receipts, and file diffs
- Managing CLI upgrades/rollbacks between legacy `grok` (1.x), `cursor-agent`, and the unified Grok Build CLI 2.x, or troubleshooting Windows sandbox and security-software blocks

## Installation

Install the full skill directory from this repository:

```text
$skill-installer
Please install the full skill package from https://github.com/DreamSoul-AI/knowledge/tree/main/skills/grok-build.
```

## Usage

- Core instructions: [SKILL.md](../SKILL.md)

## References

- [Headless invocation, 2.x upgrade, and Windows troubleshooting](headless.md)
- [Legacy Cursor Agent CLI compatibility and Windows receipts](cursor-agent-compat.md)
