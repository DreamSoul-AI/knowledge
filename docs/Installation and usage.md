# Installation and usage

Source packages may be nested under categories. Copy the complete leaf path linked from the homepage. Installed packages remain flat under stable IDs. Registered root-level copies preserve legacy paths; the catalog validates and deduplicates them.

[中文](安装与使用.md) · [Back to home](../README.md)

## Install in Codex

For Workspace or Knowledge setup/update, start with [workspace-management](../skills/workspace/workspace-management/references/README.md). First Workspace preparation uses workspace-install; the existing direct entry skills remain available. Before the router is installed, send:

```text
Use the existing skill-installer to install https://github.com/DreamSoul-AI/knowledge/tree/main/skills/workspace/workspace-management, then choose the setup/update route for my Workspace and Knowledge targets and fetch only missing dependencies. Continue public first installation if private Workspace access is unavailable.
```

Send this message to Codex to install one skill:

```text
$skill-installer
Install the skill at:
https://github.com/DreamSoul-AI/knowledge/tree/main/skills/research/paper-analysis
```

Use the complete source path linked from the homepage, including its categories.
To install manually for a project, copy the entire skill directory into
`<project>/.agents/skills/`. Keep SKILL.md and all bundled directories, including scripts/, together.

After installation, ask Codex to use the skill, for example:
“Use paper-analysis to analyze this paper.”

The former `ai-work-message` skill is now `work-message`. Install the complete
[work-message directory](../skills/work/communication/work-message/). Preserve personal changes before
replacing an old installation, and keep only the new skill active. Old document
URLs remain migration notices; they are not a second installable package.

Conversation skills now use `conversation-management`, `conversation-review`, `conversation-archive`, `conversation-resume`, `conversation-refresh`, and `conversation-wrap-up`. Previous names `codex-conversation-management`, `codex-conversation-review`, `codex-conversation-archive`, `resume-chat` (earlier `resume-interrupted-chat`), `refresh-chat`, and `wrap-up` are migration references only. Preserve personal changes when replacing complete packages and keep only the current names discoverable; do not install old names as additional active skills.

Use [conversation-maintenance](../skills/conversation/conversation-maintenance/SKILL.md) for inspecting conversation environments, attachment relationships and authorized cleanup. Use [conversation-management](../skills/conversation/conversation-management/SKILL.md) for organizing projects and sidebars.

## Structure

- `skills/<category>/.../<name>/SKILL.md`: when to use the skill and how to perform the task.
- `skills/<category>/.../<name>/agents/openai.yaml`: Codex interface metadata.
- `skills/<category>/.../<name>/references/`: English and Chinese guides, read when relevant.
- `tools/<name>/`: standalone tools with their own scripts and guides.
- `automations/<name>/`: task prompts, example configuration and bilingual guides.

Each guide is maintained inside its skill. Links to other skills on GitHub are
further reading unless explicitly declared as required dependencies. For example, conversation-archive requires the complete conversation-review package.

## Conversations

Use the available records and tools for the current platform. The bundled raw-record reader and verified immutable archive currently target Codex JSONL. Codex project/sidebar changes and remote resume or refresh require the relevant native chat tools; a generic skill name does not imply those operations are supported on every platform. Supplied public Markdown or text can be reviewed within its actual coverage without claiming access to a Codex original.

conversation-archive requires the complete conversation-review package beside it. Install both complete paths; knowledge-install includes the declared dependency automatically. conversation-review can also be used independently.

## Recruiting

Install any skill by its directory, then invoke it with a role name from the workspace that contains your recruiting materials. Point its project instructions or recruiting index to your current template, approved public company introduction and role documents. Cloud documents require an available connector and access. Publishing skills does not publish job postings.

## CPU Memory Cleanup

The [product repository](https://github.com/DreamSoul-AI/cpu-memory-cleanup) owns the full Skill, Rust runtime, installers and platform limits. Keep the [released v0.5.2](https://github.com/DreamSoul-AI/cpu-memory-cleanup/releases/tag/v0.5.2) CLI and its product installation guides. That release does not contain MCP; its existing assets and hashes must not be reused as MCP artifacts. Knowledge does not copy the service or silently replace external runtimes through its skill catalog.

Product [PR #68](https://github.com/DreamSoul-AI/cpu-memory-cleanup/pull/68) merged the repaired 0.5.3 source into `dev` at `54e86f8848146bf1ceffb1f69b442538ef7a5ad9`; read the [fixed candidate MCP guide](<https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/d81153e933b005f9a9f564d95f53ef0b34b0fbe4/docs/agent-skill/MCP.md>). The repaired Skill ZIP includes `THIRD_PARTY_NOTICES.txt`, and its installer checks required files before creating the destination; use the matching [candidate package identities](<https://github.com/DreamSoul-AI/cpu-memory-cleanup/blob/d81153e933b005f9a9f564d95f53ef0b34b0fbe4/docs/agent-skill/Knowledge采用候选.md>). The MCP version is not yet an official Release; public-asset installation and host registration remain pending.

For an authorized candidate evaluation, use both the product portable runtime and Skill package: the instruction ZIP does not contain the EXE. Follow the product `install-mcp.ps1` with an explicit `-ExecutablePath` and a new `-InstallDirectory`; verify `--tool-info` reports `mcp.transport=stdio`, the actual version/build_id and hash. Reject a runtime without MCP. The installer refuses to overwrite an existing directory and emits an `mcp.json` candidate without editing host configuration.

Default `["--mcp"]` exposes only `memory_status`, `memory_targets` and `memory_result`. Ordinary reads have `output_dir=null` and create no run record; result lookup is for explicitly saved results only. Maintenance requires actual per-task authorization, opt-in `--allow-maintenance` and per-call `confirmed=true`; flags do not grant permission. Preserve process identity checks and partial outcomes, never broaden cleanup or auto-retry. The CLI remains available. MCP currently serializes requests, without in-progress cancellation or cross-instance locking; it is not a new resource scheduler.

Before switching discovery/install links, the product owner must supply the final merged revision, release tag, public portable/Skill assets and matching checksums. Reinstall from those actual release assets using the product workflow and check the existing CLI. Then, only with authorization, merge host configuration while retaining other services and verify discovery/read-only calls from the host itself. Source integration, public-asset installation, host registration and maintenance authorization are separate gates. Until those gates pass, retain the released CLI and never replace the old v0.5.2 artifacts with an unpublished candidate.

## Disk Cleanup

Use Disk Cleanup on Windows with Python 3.10 or later. Follow the product repository’s [source installation and CLI guide](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/README.md#使用) (Chinese). For Agent use, start from its [disk-cleanup skill](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/skills/disk-cleanup/SKILL.md) (Chinese). These links point to the same public development snapshot.

The [scoped Agent CLI guide](https://github.com/DreamSoul-AI/disk-cleanup/blob/2a532f15b1ce2dc6bfdf126839500e3d85bdc7b1/README.md#agent-按名单清理) covers `scan-scope`, `preview-targets` and `apply-plan`. Inspect the preview and obtain separate authorization for the identified files before applying the plan. The CLI is available from source. A formal installation package is pending. See the [product release page](https://github.com/DreamSoul-AI/disk-cleanup/releases) for availability.

### Scoped MCP candidate

Use the [thin discovery and evaluation guide](../tools/disk-cleanup/README.md) for the candidate in product [PR #16](https://github.com/DreamSoul-AI/disk-cleanup/pull/16), pinned to `6ea591b35d64a9681a39647832009f2f1ecb7d5e`. Its [complete Skill](https://github.com/DreamSoul-AI/disk-cleanup/blob/6ea591b35d64a9681a39647832009f2f1ecb7d5e/skills/disk-cleanup/SKILL.md) and [MCP source setup](<https://github.com/DreamSoul-AI/disk-cleanup/blob/6ea591b35d64a9681a39647832009f2f1ecb7d5e/docs/MCP%20使用说明.md>) remain product-owned. The product maintainer is continuing integration of this repaired candidate, with same-version review by the main coordinator. CI success does not establish product adoption. No official release package is available.

The three tools are `get_capabilities`, `scan_scope` and `read_report`. Scanning reads an authorized scope and writes receipts to an explicitly configured independent state directory, so `scan_scope` is not read-only. Save a client-generated `operation_id` before calling; reuse it with the original parameters to recover the historical result without rescanning. Keep unknown, partial and missing-report outcomes visible. Cleanup, migration and command passthrough are outside this MCP surface.

Knowledge keeps this entry outside its installable Skill catalog, so `all` does not install the candidate. Authorized source evaluation follows the fixed product guide; an official package requires the product release and matching checksums. Host registration requires separate authorization and real host discovery/call validation. The earlier CLI snapshot remains a separate source setup route.

## Design

The complete workflow and translation manuals are maintained in the Figma repository; knowledge provides discovery and installation links without a second maintained copy.

For Figma Design, download the ZIP from the Figma release page. Extract the entire `figma-design` folder into `<project>/.agents/skills/`, then invoke `$figma-design` in Codex. The ZIP includes the instructions, Node.js tools, and bundled dependencies. Use the install steps on the release page for runtime requirements. If upgrading an installation named `figma-design-delivery`, preserve personal changes before replacing it with the complete new package, and avoid loading both names.
