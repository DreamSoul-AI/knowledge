# AIOS UX drafting · V3.2 experimental

[中文](README_zh.md) · [Agent instructions](../SKILL.md)

Send the following installation request in Codex, or copy the complete `skills/product/aios-ux-draft` directory into your host's skills directory. Keep agents, references and scripts together. Preserve local settings and refresh skill discovery.

```text
$skill-installer Install https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft
```

## Try a draft

In a configured project, select this skill and provide a feature ID such as `M02` or attach a specification. You can also say `$aios-ux-draft Draft the attached feature`. Open the returned Figma frame and check the entry point and main action. The design owner takes over edits. Say “review only, no edits” to inspect an existing design.

## One-time project setup

Use approved project settings or specify a private `aios-ux-draft.local.json` outside the repository. See the [configuration example](README_zh.md). Supply your feature table, design reference, repository and reviewer as needed. ID lookup requires table access. Connect a native Figma editing tool with access to the source page, published components and write access to the team page. No .fig download is required. Keep credentials in the connector.

Pass only the figma object as config. Replace sample values with verified file keys and API node IDs. For T01, list the five initial component keys in this order — sidebar, menu, header, composer and navigation. Each corresponding variantKeys array lists extra approved variants. Empty lists allow only the initial variants. Omit both template IDs and key arrays for other layouts.

## Review

Check [placement](canvas.md), [component provenance](components.md) and [template validation](template.md). Missing controls or unverifiable sources block review. Report the frame links, tested interactions, gaps and [handoff draft](review.md). Sending a message, updating a record and committing code each require explicit authorization.
