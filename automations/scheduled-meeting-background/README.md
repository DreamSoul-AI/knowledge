# Scheduled meeting background

English | [简体中文](README_zh.md)

Run Meeting Background to prepare the operator's section for an upcoming meeting. Different series can share this definition with separate authors, log sources, schedules and draft destinations.

Schedule before the relevant meeting. Monday at 08:00 in Asia/Shanghai is an example. Configure each meeting series independently.

Fill the operator's [configuration](config.example.yaml) and run the [prompt](prompt.md). Configure scheduling with the native scheduler. In Codex, the default is a local Heartbeat. Immediately preview a specific scheduled time with read-only or isolated output and keep the receipt. Preview two meeting series in the same period and verify their sources, section order, draft destinations and target headings. Rerun the same period to check reuse.

Uses the operator’s adopted `meeting-background` skill. Set its actual installed or source entry in `skills.meeting-background` in the configuration, using a complete package the operator is allowed to access; this definition does not distribute a personal skill.
