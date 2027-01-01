# Product trial product-trial

[中文](README_zh.md) · [Skill instructions](../SKILL.md)

Use Computer Use to follow a product from first contact and installation or web access through first success and subsequent use. Deliver a trial report, coverage and actual artifacts.

Use `$product-trial` for trials previously handled by `product-usability-test` or `product-trial-collection`. AI trials can flag hard-to-find controls and recovery problems. Claims about human experience require evidence from participants.

## Install

Install the [complete directory](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-trial) with your existing skill installer, or use its existing script and your actual host destination:

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/product/product-trial --dest <actual-host-skills-directory>
```

Keep the entire package together and check host discovery after reload. Each step installs independently. Installation grants no product access.

## Use and delivery

“Use `$product-trial` starting at the official site. Make a brief from the supplied files and check whether the export remains editable. Stop for review.” Specify platform, permissions, time limits and destination. Record where missing access or computer control stopped the trial.

For free exploration use the [role guide](../role-sampling.md) with public interviews or supplied roles. A specified task can run directly. Preserve free exploration before revealing a scripted comparison. Record each path and independent follow-up checks separately. Mark skipped setup on existing installations. Distinguish actual AI actions from simulated choices, which cannot establish real user opinions or market prevalence.

Report before use, before follow-up checks and at delivery. Include event IDs, outputs, coverage denominator and gaps. Respect authorization for installation, registration, payment, sending, deletion and permission changes. Protect private material and do not publish automatically.

When asked to measure interaction effort, add one summary line per feature for clicks, distinct controls, input method and character count, messages sent in the product, human takeovers, retries, elapsed time and evidence. Follow the [interaction recording guide](interaction-recording.md): agree the start and completion criteria first, reuse event IDs, distinguish Browser Use web actions from Computer Use desktop actions without double-counting handoffs, and preserve initial attempts separately from follow-up checks. Missing evidence remains unknown; tool calls are not clicks and a download notification does not establish delivery. These measurements are optional for ordinary trials.

Run independently for known products. Use `$product-search` for discovery. When analysis is requested too, deliver the trial report before `$product-analysis`. Respect review stops even after additional checks. Resume with confirmed evidence without repeating trials. See [report handoff](report-handoff.md).

## Reader preferences

If needed, save the [blank preference template](../trial-reader-preferences.template.md) as `trial-reader-preferences.local.md` in this package root. Explicit current preferences take priority; use confirmed content or an actual handoff path without relying on a neighboring package directory. Without preferences, use plain language. Follow [preference and legacy handoff rules](reader-preferences.md): preserve local changes and migrate only known old USER.md Part 1 report preferences, never identities/accounts. Filled files remain private.
