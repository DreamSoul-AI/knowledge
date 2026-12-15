# code-to-figma-workflow

Reconstruct an existing product in editable Figma from a specific code version. The workflow also delivers a product overview, a source-linked feature inventory, a clickable prototype, UX and wireframes, component classifications, specifications, and acceptance records.

See the [workflow rules](../SKILL.md) and the [Chinese guide](README_zh.md).

## Inputs and setup

- Provide a repository or local source path, the target version or working tree, and the product scope.
- Provide the target Figma file and an available editing connection. Use the project's own runtime, a supported preview, or same-version screenshots as evidence. Record any runtime states you cannot verify.
- Supply any relevant design, naming, or component library rules. The complete skill directory can be installed using the [repository guide](../../../docs/Installation%20and%20usage.md#install-in-codex), or the agent can read its local `SKILL.md` directly.

## Starting prompt

```text
Use $code-to-figma-workflow for the full code-to-Figma workflow.
Read the full official SKILL.md and record the exact source and commit in the delivery README.
https://github.com/DreamSoul-AI/knowledge/blob/main/skills/code-to-figma-workflow/SKILL.md

Source: [repository URL or local path, with branch, commit, or version]
Figma target: [file URL]
Document destination: [directory, or leave blank]

Inventory the product. Use the product overview structure in SKILL.md, including
the two opening sections and nine chapters, or verify their equivalents in the project template.
Trace each feature and UI state to source, Figma,
and evidence. Deliver the editable UI, clickable prototype, UX, wireframes,
components and specifications, and acceptance records.

Use my specified directory or the project's established delivery directory.
If neither is clear, ask me once before writing. If I do not specify an
alternative, use 交付/<project name> under the current workspace.

Link the code version, launch instructions, Figma design and playback, and
local deliverables from README.md. Verify visual fidelity, Figma structure,
and actual prototype playback separately. Report passed and applicable totals for
each type of check, and list items pending, blocked, or needing fixes. Continue
remaining work in scope and mark complete only when all applicable requirements pass.
```
