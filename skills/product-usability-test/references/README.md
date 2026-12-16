# product-usability-test

[中文](README_zh.md) · [Skill instructions](../SKILL.md)

Install the [complete skill directory on main](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product-usability-test) in your client's skills folder. Keep both subskills, references and all root files together. When upgrading, copy only your Part 1 entries from the old skill’s collection or root `USER.md` into the new local preferences file.

## Setup

To customize reports, save a copy of the [reader preferences template](../product-trial-collection/trial-reader-preferences.template.md) as `trial-reader-preferences.local.md` in the collection folder and fill in your preferences. Both subskills use this local file.

The [role-sampling guide](../product-trial-collection/role-sampling.md) instructs the agent to sample an occupation and interview from [Uses This](https://usesthis.com/categories/). It simulates a working day based on documented habits without a scripted task. The reader and the simulated user can differ.

[DreamSoul product background](../product-trial-analysis/dreamsoul-product-background.md) already describes DreamSoul’s local personal agent. It is used for comparison only after independent findings are formed. You can provide another comparison target or skip comparison.

## Use

Invoke `$product-usability-test` with the product or materials, mode, time limit and permissions.

- **Automatic by default** runs [collection](../product-trial-collection/) followed by [analysis](../product-trial-analysis/). Updates cover the role and timing at the start, actions and obstacles after free exploration, coverage and gaps after follow-up checks, and findings and recommendations at the end. The trial report is delivered before analysis starts automatically. Both reports are retained separately.
- **Staged execution** pauses after the trial report. Request staged execution when starting, then say “continue analysis” to reuse the collected evidence. Additional checks do not remove this pause.
- **Collection only** uses Computer Use for free exploration, then checks remaining features and settings separately. The report includes coverage, artifacts and any gaps. Specify a free-use duration or a total time limit.
- **Analysis only** works from existing evidence. Supply prior conclusions and new records for updates. The agent examines relevant evidence and counterexamples and marks uncertain findings.

Live trials require computer control and authorized product access. Random sampling requires internet access or supplied interview material. Simulated behavior cannot establish real-world prevalence. Reports follow your destination or project conventions, otherwise they are saved by run. Without file access, reports are delivered separately in chat. Clients without live updates receive the stage log at the next available reply.
