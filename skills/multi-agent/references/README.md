# Multi-Agent Collaboration (`multi-agent`)

**English** | [中文](README_zh.md)

Coordinate multiple agents for task decomposition, verification, and continuity—supporting lead-worker orchestration, shared-ledger swarms, and continuous executor/supervisor loops.

## When to Use

- Parallelizing complex work across independent subagents
- Establishing clear ownership, single-writer boundaries, and verification handoffs

## Installation

Install the full skill directory from this repository:

```text
$skill-installer
Please install the full skill package from https://github.com/DreamSoul-AI/knowledge/tree/main/skills/multi-agent.
```

## Usage

- Core instructions: [SKILL.md](../SKILL.md)
- Use goal-setting to define or revise objectives. Use lifelong when the same lead needs to resume across turns. This skill owns delegation and acceptance in either case.

## References

- [Collaboration architectures and selection](architectures.md)
- [Continuous execution and supervision](continuous.md)
- [Collaboration experiment protocol](experiment-protocol.md)
