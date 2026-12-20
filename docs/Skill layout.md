# Skill source layout

The homepage follows the source categories. Each link selects a complete leaf
package with a `SKILL.md` entrypoint. Category directories contain navigation and
are not installed as skills.

```text
skills/
  agent/
    planning/       alignment, brainstorm, goal-setting
    execution/      lifelong
    experiment/     agent-experiment
    coordination/   agent-hub, agent-patrol, multi-agent
    rsi/            learning: learn, lexicon
  work/             logs, todo collection, summaries, messages, synchronization,
                    general research and work closeout
  workspace/        workspace setup, management and synchronization
  knowledge/        knowledge-install, knowledge-update
  automation/       automation-install
  meeting/          calendar-meeting-archive, meeting-minutes
  research/         literature search, paper analysis/intake and research plans
  google/           Colab and Antigravity
  lark/             authorization reuse
```

The authoritative package paths and registered compatibility mirrors are in
[skill-catalog.json](../skills/knowledge/knowledge-update/references/skill-catalog.json).
Other established entries retain their existing source paths. This change does
not rename packages or move their internal reference documents into a new skill.
There are 35 registered root mirrors. The learning category includes experience
learning and lexicon, using the established `agent/rsi/` source directory.
Conversation, Grok, product trials and
most engineering and recruiting packages keep their root source paths. Their
homepage labels are browsing categories, not a claim that these remaining source
directories have already moved.

The homepage uses Development for development and project-testing capabilities,
and System for hardware and operating-system tools. Existing `skills/engineering/`
source paths and stable skill IDs remain as recorded in the catalog.

The root historical paths remain complete compatibility copies. The catalog
checks every file against its classified package before resolving the stable ID.
An ID is installed once, under the same flat host directory name. The two
installer and updater bootstrap paths remain available to older clients.

When changing a classified package, update its registered root mirror in the same
change and run the catalog and installer checks. Cross-package documentation links
in newly classified packages point to a fixed earlier source version so the same
bytes work from the source tree and from a flat installation. Package-local
references remain relative.

Personal logs, todo collection and overall work closeout are grouped with daily
work. Product trials remain under Product, Figma is indexed under Design, and
general research belongs to Work. Meeting archive names retain their existing
IDs. The [repository documentation convention](knowledge%20文档规范.md) describes
how to keep the bilingual homepage aligned with this layout.
