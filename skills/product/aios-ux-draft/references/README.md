# AIOS UX drafting · V3.5 experimental

[中文](README_zh.md) · [Agent instructions](../SKILL.md)

Send the following installation request in Codex, or copy the complete `skills/product/aios-ux-draft` directory into your host's skills directory. Keep agents, references and scripts together. Preserve local settings and refresh skill discovery.

```text
$skill-installer Install https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft
```

## Try a draft

Select the skill and attach a specification, paste text, provide a local file path, share a GitHub or Feishu link, or send a feature ID. With a readable spec you can draft without a Feishu record or ID. For example, send `$aios-ux-draft Draft the account settings flow from docs/accounts.md`. The agent follows the referenced Git revision and separates requested features from background references.

Open the Figma link and walk through the flow. Request changes by naming the step. A missing or ambiguous record leaves the draft available for review. Once the correct Feishu record and comment preview are shown, reply “Confirm” to submit that revision and mention the bound reviewer. Earlier feedback cannot authorize a later comment. Say “review only, no edits” for read-only work.

## One-time project setup

Use approved project settings or specify a private `aios-ux-draft.local.json` outside the repository. See the [configuration example](README_zh.md). Supply the design reference, repository and feature table as needed. Table lookup and comment submission require Feishu access. Drafting from a document requires access to the source and to Figma. Connect a native Figma editing tool with access to the source page, published components and write access to the team page. No .fig download is required. Keep credentials in the connector.

Pass only the figma object as config. Replace sample values with verified file keys and API node IDs. For T01, list the five initial component keys in this order — sidebar, menu, header, composer and navigation. Each corresponding variantKeys array lists extra approved variants. Empty lists allow only the initial variants. Omit both template IDs and key arrays for other layouts.

## Fixed reviewer

The maintainer provisions `~/.config/aios-ux-draft/reviewer.json` outside the package. Set `reviewer`, `appId` and `reviewerOpenId` to the verified full name, Feishu application ID and reviewer Open ID for that application. Keep these values out of task input. Regenerate old previews. Only the bundled script may post. Missing or mismatched identity and self-mentions stop delivery. Do not fall back to the UI.

## Review

Check [placement](canvas.md), [component provenance](components.md) and [template validation](template.md). Missing controls or unverifiable sources block review. Follow the [confirmation and comment procedure](review.md). Use Python 3.9+ and a signed-in lark-cli with comment permission. Configure featureTable with the table and view. Wait for the author's explicit confirmation of the preview, post once per record and revision, then verify the mention. No direct messages, field edits or repository writes are included.
