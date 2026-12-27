# Skill source layout

The bilingual homepages link to complete canonical leaf packages. Source
categories provide navigation; installation uses stable IDs in a flat host
skills directory.

```text
skills/
  agent/
    planning/       alignment, brainstorm, goal-setting
    execution/      lifelong
    experiment/     agent-experiment
    coordination/   agent-hub, agent-patrol, multi-agent
    rsi/            learning: learn, lexicon
  conversation/     seven independent conversation skills
  work/
    records/        personal-log, work-summary
    tasks/          todo-collection, project-progress-sync, work-wrap-up
    information/    general-search, document-sync
    communication/  work-message
  development/
    code/           code-analysis, code-design, development-plan, filescan
    environment/    python-environment
    repository/     repository-setup, github-maintenance, github-summary
    deployment/     public-website-deployment
  product/          product-search, product-trial, product-analysis
  hr/recruitment/   recruitment-research, recruitment-posting, recruitment-plan
  meeting/          meeting-archive, meeting-minutes
  workspace/        workspace-install, workspace-management, workspace-sync
  knowledge/        knowledge-install, knowledge-update
  automation/       automation-install
  research/         literature-search, paper-analysis, paper-intake, research-plan
  finance/          investment-research
  google/           Colab and Antigravity
  lark/             lark-auth-reuse
```

Testing and Figma Design remain in their own repositories. The homepage links
their installation instructions. Grok Bot and Build retain established root
package paths; the historical Grok router remains registered compatibility.

## Install complete packages

The [catalog](../skills/knowledge/knowledge-update/references/skill-catalog.json)
maps stable IDs to source paths. For example, `skills/work/information/general-search/`
installs as `<host skills>/general-search/`. Each leaf includes its instructions,
metadata, guides, scripts, templates and resources. Category folders are navigation.

The installer expands declared required packages, such as conversation-review
for conversation-archive. [Product Research](../skills/product/README.md) names
a workflow. Install product-search for discovery, product-trial for
hands-on trials and product-analysis for interpretation. Each can run alone.
Handoffs use stable IDs and explicit evidence and preference paths.

## Update paths and names together

Root copies in `legacy_mirrors` are complete byte-equivalent compatibility copies.
Update them with their canonical package. The catalog checks all files and installs
each identity once, preserving existing bootstrap and source consumers.

Official renames map calendar-meeting-archive to meeting-archive,
both product-usability-test and product-trial-collection to product-trial, and product-trial-analysis
to product-analysis. `historical_paths` locates the original embedded packages.
Existing product-search installations now provide discovery. Review old trial
callers and select product-trial for them. Old automatic analysis
callers should explicitly request a handoff to product-analysis.

For an installed legacy bundle, the updater promotes the analysis child first.
It merges the collection child and local preferences into the staged trial
package. Conflicts and explicit holds retain the old parent and embedded paths.
Backups stay outside the discovery root.

See [adoption and migration](../skills/knowledge/knowledge-update/references/adoption.md)
for preview, writable layers, caller review and recovery. Successful reruns do not
rewrite unchanged packages or state. Installation, host discovery and model
invocation are verified separately.
