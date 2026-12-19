# Automations

English | [中文](README_zh.md)

Reusable prompts and configuration examples for recurring tasks. Automations compose installed skills and platform tools. The user's environment maintains scheduling, authorization and runtime state.

## Codex deployment

In Codex, default to a local Heartbeat continuing the specified chat. Use a standalone local project cron only when explicitly requested for independent project work or a new task per run. This is a Codex deployment choice, not a rule for other platforms. Configure the actual chat, timing and state through the host scheduler, outside shared prompts.

## Automation registry

| **Automation** | **Reference schedule** | **Definition status** | **Validation** | **Entry points** |
| --- | --- | --- | --- | --- |
| scheduled-meeting-summary | Deployer-configured frequency, time and timezone | First version | Manual checks passed; new writes and triggering pending | [Guide](scheduled-meeting-summary/README.md) / [Prompt](scheduled-meeting-summary/prompt.md) / [Configuration](scheduled-meeting-summary/config.example.yaml) |
| scheduled-email-summary | User-configured | First definition | Outlook read and summary format verified; other providers and scheduling pending | [Guide](scheduled-email-summary/README.md) / [Prompt](scheduled-email-summary/prompt.md) / [Configuration](scheduled-email-summary/config.example.yaml) |
| scheduled-workspace-sync | Deployer-configured frequency, time and timezone | First definition | Full check validated; updates, refresh and triggering unverified | [Guide](scheduled-workspace-sync/README.md) / [Prompt](scheduled-workspace-sync/prompt.md) / [Configuration](scheduled-workspace-sync/config.example.yaml) |
| scheduled-github-summary | Daily recommended; 08:30 example in the configured timezone | Shared definition | Bounded preview; natural triggering unverified | [Guide](scheduled-github-summary/README.md) / [Prompt](scheduled-github-summary/prompt.md) / [Configuration](scheduled-github-summary/config.example.yaml) |
| scheduled-conversation-maintenance | Deployer-configured frequency, time and timezone | First definition | Prior limited cleanup and isolated CLI checks; scheduling unverified | [Guide](scheduled-conversation-maintenance/README.md) / [Prompt](scheduled-conversation-maintenance/prompt.md) / [Configuration](scheduled-conversation-maintenance/config.example.yaml) |
| scheduled-learning | Deployer-configured frequency, time and timezone | First definition | Isolated intake/date/target checks; scheduler unverified | [Guide](scheduled-learning/README.md) / [Prompt](scheduled-learning/prompt.md) / [Configuration](scheduled-learning/config.example.yaml) |
| scheduled-lexicon | Daily; example 08:15 | First definition | Verify per deployment | [Guide](scheduled-lexicon/README.md) / [Prompt](scheduled-lexicon/prompt.md) / [Configuration](scheduled-lexicon/config.example.yaml) |
| scheduled-work-summary | Weekly, or daily for daily reports; Saturday 00:00 example | First definition | Verify per deployment | [Guide](scheduled-work-summary/README.md) / [Prompt](scheduled-work-summary/prompt.md) / [Configuration](scheduled-work-summary/config.example.yaml) |
| scheduled-meeting-background | Before the meeting; Monday 08:00 example | First definition | Verify per deployment | [Guide](scheduled-meeting-background/README.md) / [Prompt](scheduled-meeting-background/prompt.md) / [Configuration](scheduled-meeting-background/config.example.yaml) |

Example times are in Asia/Shanghai and can be configured at installation. Give daily and weekly work summaries distinct windows and draft destinations. Meeting backgrounds share one definition and are configured per series. Use [automation-install](../skills/automation-install/SKILL.md) for batch setup.

Register task definitions that actually exist in this repository. Add a row and maintain its directory and validation status when adding a task. A reference schedule does not mean a task is enabled. Accounts, hosting chats, scheduler identifiers and deployment status remain in each operator's environment.

The current task composes calendar-meeting-archive, meeting-minutes and document-sync to incrementally process ended meetings. A manual run through the extracted entry on 2026-11-15 performed live source scanning, existing-manuscript review and cloud comparisons, reusing artifacts and preserving conflicts and missing inputs. No material required new generation; the trial did not create duplicates to exercise writes. Generation, writes and actual scheduled triggering remain explicitly outside this run's coverage. Prior deployment success does not replace evidence for this revision. See the [run record](<../docs/运行记录 Run Record/2026-11-15 定时任务与共享资源验证.md>).

Each directory maintains English and Chinese guides, a `prompt.md` and a `config.example.yaml`. Prompts coordinate skills. Content standards, deduplication and transfer behavior remain in the referenced skills and project rules.

Copy the example configuration into the actual project's local configuration area and supply identity checks, rule sources, destinations and persistent state paths. Personal configuration, credentials, task and chat identifiers, locks, receipts and meeting material stay in the runtime environment. Check distribution contents before publication.

Before enabling, replacing or changing a deployed task, confirm its existing scheduler entry, destination, timezone, scope and authorized actions. Preserve known artifacts and progress, and validate each deployment. Scheduler changes are performed separately through the scheduling platform.


Migration: the former daily-* directories are now scheduled-meeting-summary, scheduled-email-summary and scheduled-workspace-sync. Update deployed file references explicitly, retaining their schedule, state paths and checkpoints. This definition migration does not modify tasks.

Legacy daily-* prompts are compatibility forwarding entries only; this registry lists the current definitions and examples. Natural-day reporting uses the scheduled trigger and business timezone, with an explicit one-run date taking precedence. Catch-up retains existing successful progress.
