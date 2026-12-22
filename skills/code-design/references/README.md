# Code Design (`code-design`)

**English** | [中文](README_zh.md)

Design system architecture or repository code structure. Work backward from the people or systems using the result, their goals, and the outputs they need. Derive responsibilities and interfaces before mapping them to source files and runtime behavior.

Deliverables are named Code Architecture Design and Code Structure Design. Save and review an outline for each requested document before drafting its body. Reuse existing outlines where applicable; a table of contents added afterwards is not evidence of this sequence. An outline alone does not create a user approval gate.

Check both designs against the same scenario in both directions. Trace implementation and acceptance failures back to the affected responsibilities and interfaces. Send the corrected design, failing example, and behavior to preserve to `development-plan` for verification.

## When to Use

- Defining architecture and file layout before building or refactoring a repository
- Planning interface compatibility and incremental migration for legacy code
- Using [Lean 4](design-method.md#用-lean-验证关键规则) before implementation when a critical property can distinguish design options. Reuse applicable models, group checks by rule, and carry counterexamples into both designs and later acceptance checks.

## Installation

Install the full skill directory from this repository:

```text
$skill-installer
Please install the full skill package from https://github.com/DreamSoul-AI/knowledge/tree/main/skills/code-design.
```

## Usage

- Core instructions: [SKILL.md](../SKILL.md)

## References

- [Design methodology and boundary checklist](design-method.md)

Small paired examples: [architecture decisions](example-architecture.md) and [source layout](example-structure.md).
