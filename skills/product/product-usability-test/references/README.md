# Product usability trial product-usability-test

[中文](README_zh.md) · [Skill instructions](../SKILL.md)

Coordinate two independent skills: [product-search](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-search) collects actual trial evidence, and [product-analysis](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-analysis) develops evidence-backed findings. Keep the trial and analysis reports separately. Use automatic, staged, collection-only, analysis-only or continuation mode.

## Install

Install the [complete directory](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-usability-test) with your existing skill installer, or use its existing script and your actual host destination:

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/product/product-usability-test --dest <actual-host-skills-directory>
```

Keep SKILL, metadata, references and root resources together, then verify host discovery/reload. This coordinator does not contain the other two packages. Select complete installed packages by stable ID through the host registration or an explicitly provided package location; read their actual SKILL.md. Source links are installation/navigation references, not runtime paths.

## Modes and delivery

Invoke `$product-usability-test` with the product or existing materials, mode, time limit, permissions and output destination.

- **Automatic by default:** needs `product-search` and `product-analysis`. Collect evidence, independently check remaining features and settings, save and deliver the trial report, then continue directly to analysis. Retain both reports.
- **Staged:** first uses `product-search`. Ask for staged execution or review after collection. Stop after the trial report and wait for an explicit “continue analysis”. Additional checks do not cancel this pause. Continuation uses `product-analysis` and the confirmed existing evidence without sampling or trial repetition.
- **Collection only:** uses `product-search`. Specify a free-use duration or total time limit; deliver the trial report, coverage, artifacts and gaps.
- **Analysis only / continue analysis:** uses `product-analysis`. Supply existing records and prior findings for updates. Missing evidence is identified without starting another trial.

If a selected package is missing, install it only within existing authorization, or state the dependency and affected stage. Preserve finished evidence. Do not substitute a copied instruction file for a complete package.

Updates cover role/source/timing before the trial, actions and obstacles after free exploration, coverage and gaps after follow-up checks, and findings at analysis completion. Deliver the trial report before automatic analysis. Clients without live messages receive the ordered stage log at the next available reply; staged execution still stops after collection.

## Preparation and boundaries

The local [role-sampling guide](../role-sampling.md) uses [Uses This](https://usesthis.com/categories/) interviews without a scripted task. The reader and simulated product user can differ. The supplied [DreamSoul product background](../dreamsoul-product-background.md) is optional comparison context after independent target-product findings; supply another comparison target or skip comparison.

Save the [blank preference template](../trial-reader-preferences.template.md) as `trial-reader-preferences.local.md` in this package root if needed. Current explicit preferences take priority; pass actual file paths or confirmed content between stages. Without preferences, use plain language. Follow [preference and legacy handoff rules](reader-preferences.md): preserve local changes and originals, migrate only filled report preferences from Part 1 of a known old USER.md, and never copy identity or accounts. Within a confirmed old package, the old collection directory takes precedence. Filled local preferences remain private.

Live trials require Computer Use and authorized product access. Random sampling needs network access or supplied interview/role material. Missing computer control is a blocker, not evidence of a real trial. Simulated behavior cannot establish real-user prevalence. Extra payment, sending, deletion and permission changes require applicable authorization; automatic mode does not expand it. No automatic publication.

Save reports at your specified location, project output or separate run directory, never in the installed skill. Keep versions and evidence links. Without file access, deliver complete reports separately in chat. See [report saving and handoff](report-handoff.md).
