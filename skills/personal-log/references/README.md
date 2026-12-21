# personal-log

Maintain a log using that user's confirmed configuration and authorization. See [configuration](configuration.md). Checkbox, bold, underline and TODO/month layouts below are an optional daily-continuation profile, never defaults for another user. Missing configuration means preview only for affected operations.

## Install

```text
$skill-installer
Install https://github.com/DreamSoul-AI/knowledge/tree/main/skills/personal-log
```

Keep the complete skill folder and preserve existing customizations. Publishing does not install or enable the skill. The log URL and identity come from the current project's USER.md, not from bundled private records. Feishu editing requires the available lark-doc capability and the user's access.

## Configure your own log

Use an existing USER.md configuration, or prepare a user-confirmed local Markdown profile from the [blank template](local-profile.template.md). It may live at `references/local-profile.md` in the installed skill, or outside the skill with a pointer in USER.md. Each user defines their own targets, work/private boundaries, timezone, layout, markers and operation phrases. Shared installations must explicitly select the right user's file.

For example, a user may define “rollover cleanup” as archiving the log's current date, preparing its next date and cleaning old records, while “organize/clean the log” keeps the date. These are optional mappings, not defaults. Report actual from/to dates when rolling over.

Preserve filled profiles during updates; never overwrite them with the template or distribute real profiles, accounts or private log links. Configuration records preferences, not permission for an operation. See [configuration](configuration.md) for the complete boundaries. The released installation source is `main`.

## Use

For a same-day update, check the original item when there is evidence of work today. Bold the title for tomorrow's follow-up. When the item is finished or explicitly off tomorrow's agenda, remove bold and keep today's checkmark. Preserve manual edits when plans are unclear. Leave the date, history and strikethroughs untouched.

Ask to clean a specified historical date, prepare the next date after manual archiving, or perform a complete rollover. Existing manual progress must be read first to avoid duplicate archives or date advancement. Editing a draft is separate from authorization to maintain the real log.

A checked item records work done that day, not completion of the entire project. Remove bold and underline from the specified historical date while retaining checked records, hierarchy, colors, links and other styling. For the new day, first uncheck every old-day checked item. Keep bold on continuing items; uncheck non-bold items before temporarily striking them through instead of deleting them. Strikethrough does not replace unchecking, and retaining an item does not mean retaining its old checkmark. Historical checkmarks remain unchanged. During a full rollover, save the old day's original styling and use it to prepare the new checklist before clearing historical emphasis. Cleaning an old date leaves the current checklist and its bold emphasis alone.

[Complete workflow](../SKILL.md) · [中文](README_zh.md)
