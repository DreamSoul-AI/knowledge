# Scheduled lexicon maintenance

English | [简体中文](README_zh.md)

Run Lexicon against the configured project, repository and personal dictionaries. The hosting agent must be able to read the dictionary entry points in AGENTS.md. When scheduled learning is also installed, choose `vocabulary.mode: external` in its configuration so that dictionary writes have one owner.

Daily is recommended. A weekly or other cadence can be configured.

Fill the operator's [configuration](config.example.yaml) and run the [prompt](prompt.md). Configure scheduling with the native scheduler. In Codex, the default is a local Heartbeat. Immediately preview a specific scheduled time with read-only or isolated output and keep the receipt. Check one new entry, ordinary input and a repeated run. A project term stays in that project, a repeated correction produces no write, and the personal dictionary stays unchanged.

Related skill [lexicon](../../skills/lexicon/SKILL.md).
