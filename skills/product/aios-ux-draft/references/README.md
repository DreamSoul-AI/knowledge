# AIOS UX drafting · V3.4 experimental

[中文](README_zh.md) · [Agent instructions](../SKILL.md)

Send the following installation request in Codex, or copy the complete `skills/product/aios-ux-draft` directory into your host's skills directory. Keep agents, references and scripts together. Preserve local settings and refresh skill discovery.

```text
$skill-installer Install https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft
```

## Try a draft

In a configured project, select this skill and provide a feature ID such as `M02` or attach a specification. You can also say `$aios-ux-draft Draft the attached feature`. Open the returned Figma frame and check the entry point and main action. Walk through the flow. Reply “Confirm” to post the previewed comment on the matching Feishu record with a real mention of the configured reviewer and a frame link. Request changes to review a new draft first. Say “review only, no edits” to inspect an existing design.

## One-time project setup

Use approved project settings or specify a private `aios-ux-draft.local.json` outside the repository. See the [configuration example](README_zh.md). Supply your feature table, design reference, repository and reviewer as needed. ID lookup requires table access. Connect a native Figma editing tool with access to the source page, published components and write access to the team page. No .fig download is required. Keep credentials in the connector.

Pass only the figma object as config. Replace sample values with verified file keys and API node IDs. For T01, list the five initial component keys in this order — sidebar, menu, header, composer and navigation. Each corresponding variantKeys array lists extra approved variants. Empty lists allow only the initial variants. Omit both template IDs and key arrays for other layouts.

## Fixed reviewer

The maintainer provisions `~/.config/aios-ux-draft/reviewer.json` outside the package. Set `reviewer`, `appId` and `reviewerOpenId` to the verified full name, Feishu application ID and reviewer Open ID for that application. Keep these values out of task input. Regenerate old previews. Only the bundled script may post. Missing or mismatched identity and self-mentions stop delivery. Do not fall back to the UI.

## Review

Check [placement](canvas.md), [component provenance](components.md) and [template validation](template.md). Missing controls or unverifiable sources block review. Follow the [confirmation and comment procedure](review.md). Use Python 3.9+ and a signed-in lark-cli with comment permission. Configure featureTable with the table and view. Wait for the author's explicit confirmation of the preview, post once per record and revision, then verify the mention. No direct messages, field edits or repository writes are included.
