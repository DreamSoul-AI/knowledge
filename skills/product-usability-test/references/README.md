# product-usability-test

[中文](README_zh.md) · [Skill instructions](../SKILL.md)

Install the [complete dev directory](https://github.com/DreamSoul-AI/knowledge/tree/dev/skills/product-usability-test) in your client's skills folder. Keep both subskills, references and all root files together. When upgrading, transfer only your Part 1 entries from the old root USER.md into the collection folder’s USER.md. Keep the new Part 2 intact.

## Setup

Fill in only Part 1 of [USER.md](../product-trial-collection/USER.md#part-1) with your work, familiar topics and preferred explanations. Analysis reads Part 1 directly from the collection folder, even when run separately. Keep personal details local.

[Part 2](../product-trial-collection/USER.md#part-2) already instructs the agent to sample an occupation and interview from [Uses This](https://usesthis.com/categories/). It simulates a working day based on documented habits without a scripted task. The reader and the simulated user can differ.

[Product.md](../product-trial-analysis/Product.md) already describes DreamSoul’s local personal agent. It is used for comparison only after independent findings are formed. You can provide another comparison target or skip comparison.

## Use

Invoke `$product-usability-test` with the product or materials, mode, time limit and permissions.

- **Full workflow** runs [collection](../product-trial-collection/) followed by [analysis](../product-trial-analysis/) and delivers a single research report with traceable evidence.
- **Collection only** uses Computer Use for free exploration, then checks remaining features and settings separately. The report includes coverage, artifacts and any gaps. Specify a free-use duration or a total time limit.
- **Analysis only** works from existing evidence. Supply prior conclusions and new records for updates. The agent examines relevant evidence and counterexamples and marks uncertain findings.

Live trials require computer control and authorized product access. Random sampling requires internet access or supplied interview material. Simulated behavior cannot establish real-world prevalence. Results appear in chat unless a destination or project convention applies.
