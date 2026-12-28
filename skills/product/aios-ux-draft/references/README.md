# AIOS UX drafting · V3.7.2 experimental

Check the actual entry corner, slider stops and wiring, consent dialog and retained text. Keep independent features in separate source sections and repair mismatches before handoff.

[中文](README_zh.md) · [Agent instructions](../SKILL.md)

Send the following installation request in Codex, or copy the complete `skills/product/aios-ux-draft` directory into your host's skills directory. Keep agents, references and scripts together. Preserve local settings and refresh skill discovery.

```text
$skill-installer Install https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft
```

## Try a draft

Use an existing published component first. If a complete pattern is unavailable, compose existing instances in Auto Layout, preserve their styles and verify the published sources. Do not draw replacement controls.

Explicit interaction and placement requirements take priority. The agent uses existing AIOS flows for missing details, checks the actual frames, corrects mismatches and replays the demo before handoff.

Select the skill and attach a specification, paste text, provide a local file path, share a GitHub or Feishu link, or send a feature ID. With a readable spec you can draft without a Feishu record or ID. For example, send `$aios-ux-draft Draft the account settings flow from docs/accounts.md`. The agent follows the referenced Git revision and separates requested features from background references.

Open **Autoplay** to watch the complete flow hands-free. Use **Design** to inspect the source frames. Request changes by naming the step. A missing or ambiguous record leaves the draft available for review. Once the correct Feishu record and comment preview are shown, reply “Confirm” to submit that revision and mention the bound reviewer. Earlier feedback cannot authorize a later comment. Say “review only, no edits” for read-only work.

## Required autoplay and optional recording

Every feature and revision needs its own native Figma flow, including drafts without a Feishu record. The agent must play the final link without input, verify every state and the unchanged originals, and run the [delivery check](autoplay.md). Missing or failed playback blocks delivery and submission. The link starts the first scene directly. A guided pointer demonstrates actions while the captions and progress bar advance. The final result returns to the directory for replay. Timed slide changes alone do not qualify.

Open the working Figma prototype and the installed [local recorder](../scripts/record.html) in the same desktop Chrome or Edge browser. Choose the presentation tab yourself, walk through the flow, then stop sharing. Review the silent clip and save it locally as MP4 or WebM. Each take lasts up to about three minutes. The recorder does not upload files.

To include a video, give Codex a team Feishu file link accessible to the reviewer. Check the updated comment preview before confirming. Skip recording unless a video is explicitly required for this delivery.

## Team setup and updates

Use the same GitHub directory for new installs and updates. Ask Codex to update the existing skill in place, keep local settings and refresh skill discovery. Retire old ZIPs.

On first use, [team_config.py](../scripts/team_config.py) checks the local cache, then tries an authenticated GitHub CLI. If needed, the agent reads only `figma/aios-ux-draft.team.json` on `main` in DreamSoul-AI/design through the GitHub connector and pipes the file contents to `python3 -B scripts/team_config.py --import -`. Connect an account with read access to design or import the same verified file from the maintainer. Team members do not enter IDs manually.

The script checks the content digest and caches the data in `~/.config/aios-ux-draft/team-<digest>.json`. This takes precedence over legacy reviewer.json. A mismatch stops setup without overwriting the file. Maintainers must release the corresponding digest when changing team data. Each user still needs their own Figma permissions and, for table lookup and handoff, Feishu access. Setup sends no messages.

## Manual setup for independent deployments

Use approved project settings or specify a private `aios-ux-draft.local.json` outside the repository. See the [configuration example](README_zh.md). Supply the design reference, repository and feature table as needed. Table lookup and comment submission require Feishu access. Drafting from a document requires access to the source and to Figma. Connect a native Figma editing tool with access to the source page, published components and write access to the team page. No .fig download is required. Keep credentials in the connector.

Pass only the figma object as config. Replace sample values with verified file keys and API node IDs. For T01, list the five initial component keys in this order — sidebar, menu, header, composer and navigation. Each corresponding variantKeys array lists extra approved variants. Empty lists allow only the initial variants. Omit both template IDs and key arrays for other layouts.

## Fixed reviewer for independent deployments

The maintainer provisions `~/.config/aios-ux-draft/reviewer.json` outside the package. Set `reviewer`, `appId` and `reviewerOpenId` to the verified full name, Feishu application ID and reviewer Open ID for that application. Keep these values out of task input. Regenerate old previews. Only the bundled script may post. Missing or mismatched identity and self-mentions stop delivery. Do not fall back to the UI.

## Review

Check [placement](canvas.md), [component provenance](components.md) and [template validation](template.md). Missing controls or unverifiable sources block review. Follow the [confirmation and comment procedure](review.md). Use Python 3.9+ and a signed-in lark-cli with comment permission. Configure featureTable with the table and view. Wait for the author's explicit confirmation of the preview, post once per record and revision, then verify the mention. No direct messages, field edits or repository writes are included.
