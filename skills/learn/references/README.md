# Learn & Experience Distillation (`learn`)

**English** | [中文](README_zh.md)

Collect lessons from work logs and feedback, review complex workflows, categorize cases, distill evidence-backed reusable practices, and track adoption status.

Cross-conversation handoffs start by checking the original thread and any existing review cutoff. Use conversation-review for the relevant public context before diagnosing evolving requirements, corrections, authority or acceptance; reuse unchanged evidence and read later changes. A clear standalone note does not require a full-history scan.

Group feedback by skill and track each independently verifiable change with its own sources and status. For example, correcting message dates and explaining the background to a new reader are separate changes to the same skill. Fixing dates leaves the writing change open. If another board reports the same date error, add its link and reproduction details to the existing date fix.

## When to Use

- Proactively check when a user names or corrects a skill, a skill/template may need improvement, or execution fails or deviates from expectations. Diagnose before changing rules; normal use with no new evidence can produce zero new entries.

- Running retrospectives, capturing lessons, or curating Learnings entries
- Evaluating whether a verified practice should graduate into a rule or skill update

## Installation

Install the full skill directory from this repository:

```text
$skill-installer
Please install the full skill package from https://github.com/DreamSoul-AI/knowledge/tree/main/skills/agent/rsi/learn.
```

## Usage

- Core instructions: [SKILL.md](../SKILL.md)

## References

- [Cross-thread coordination and ownership](coordination.md)
- [Distilling practices from sample datasets](learn-from-dataset.md)

## Where lessons go

Default to an Issue in the current project's own repository. Verify the actual project/remotes (including forks), identity, Issues availability and write scope; search all states and follow-up comments, append evidence to a related Issue before creating a new one. Return its permanent URL, conditions and evidence. No new label or per-project experience folder is required. Existing Markdown/folders and an explicitly selected channel remain valid.

If an Issue cannot be filed, retain the draft at an existing lawful writable path with the exact failure and submission state. Only when there is no source repository use a configured central intake; a writable source Issue succeeds even without central access, but is not central receipt. In the central Learnings maintainer context, merge existing intake directly into its original project topic under its REPO instead of self-filing duplicates. Central maintenance reads source Issues, including closed-item updates and comments, plus existing documents, preserving source repository and URL.

Report the Issue URL or file path, whether appended/new/reused and actually submitted or pushed, and why central intake is pending. Issue creation is separate from Git push, skill changes, installation and release. No new evidence may still mean zero new entries.
