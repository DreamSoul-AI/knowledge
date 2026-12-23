# Product discovery product-search

[中文](README_zh.md) · [Skill instructions](../SKILL.md)

Find competitors, substitutes and relevant examples from a task, a known product or a channel. Deliver a sourced shortlist.

## Install

Install the [complete directory](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/product-search) with your existing skill installer, or use its script and your actual host destination:

```text
python <existing-skill-installer>/scripts/install-skill-from-github.py --repo DreamSoul-AI/knowledge --path skills/product/product-search --dest <actual-host-skills-directory>
```

Keep the entire package together and check host discovery after reload. Each step installs independently. Installation grants no product access.

## Use and delivery

“Use `$product-search` to find ways to turn local files into a brief with citations that a colleague can edit. Stop after the shortlist.” Supply optional platform constraints, existing lists, product names or channels.

Search by user wording, deliverables and alternatives. Verify identities with publishers, merge aliases and retain source links. Distinguish where a product was discovered from its official access route. Include relevance, restrictions, unknowns and what to try. Offline work covers supplied material only.

Discovery stops before installation or use. Move trial requests previously addressed to `product-search` or `product-trial-collection` to `$product-trial`. For an explicit end-to-end request, deliver the list before handing over selected products within scope. See [list handoff](report-handoff.md).

## Reader preferences

If needed, save the [blank preference template](../trial-reader-preferences.template.md) as `trial-reader-preferences.local.md` in this package root. Explicit current preferences take priority; use confirmed content or an actual handoff path without relying on a neighboring package directory. Without preferences, use plain language. Follow [preference and legacy handoff rules](reader-preferences.md): preserve local changes and migrate only known old USER.md Part 1 report preferences, never identities/accounts. Filled files remain private.
