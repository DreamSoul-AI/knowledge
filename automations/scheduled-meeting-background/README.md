# scheduled-meeting-background

English | [简体中文](README_zh.md)

Run Meeting Background to prepare the operator's section for an upcoming meeting. Different series can share this definition with separate authors, log sources, schedules and draft destinations.

Schedule before the relevant meeting. Monday at 08:00 in Asia/Shanghai is an example. Configure each meeting series independently.

Fill the operator's [configuration](config.example.yaml) and run the [prompt](prompt.md). Configure scheduling with the native scheduler. In Codex, the default is a local Heartbeat. Immediately preview a specific scheduled time with read-only or isolated output and keep the receipt. Preview two meeting series in the same period and verify their sources, section order, draft destinations and target headings. Rerun the same period to check reuse.

Uses the operator’s adopted `meeting-background` skill. Set its actual installed or source entry in `skills.meeting-background` in the configuration, using a complete package the operator is allowed to access; this definition does not distribute a personal skill.

## Format and adoption checks

Apply an explicit new request first; otherwise use confirmed author configuration or the latest approved same-series example. Use skill defaults only for unspecified parts. An old deployed prompt's fixed order, bold text or short-summary wording must not automatically override a newer confirmed format. When intent remains ambiguous, return the useful draft and identify the exact conflict. An inaccessible example remains a gap rather than proof that no confirmed configuration exists.

Check the complete adopted package and references against its branch/fixed commit, then compare the actual deployed prompt and schedule state. A repository update, push, local installation, deployment change and successful reporting-period run require separate evidence. Do not resume a paused schedule to test it or edit deployment without authorization.

Preview two series: one whose confirmed order differs from the default, and one with no format preference. Also check unavailable examples while retaining confirmed configuration, semantic heading levels rather than bold appearance, category and independent-result coverage, and a same-period rerun preserving manual additions without duplication. Personal names, departments, documents and paths are not generic defaults. Offline previews do not verify cloud readback or natural scheduler wake-up.
