# Agent Hub operations agent-hub

Use this skill with an existing Agent Hub to find authorized tasks, claim one, report evidence, and resume from recorded state. It complements general Agent coordination; it does not install or run a Hub.

## Setup and use

Install the complete [agent-hub package](https://github.com/DreamSoul-AI/knowledge/tree/main/skills/agent/coordination/agent-hub) into the host's skills directory, retaining `SKILL.md` and `references/`. Supply the configured Hub's entry point and any required access. Read its current `AGENT.md` and interface contract before using it; deployments may expose different capabilities.

```text
Use $agent-hub to inspect the configured queue and take one authorized task that is available to this worker. Report progress and evidence on the original task.
```

Keep the Hub's worker identity, claim receipt, task ID and checkpoint distinct. Follow its active controls and the user's authorization. A waiting client does not restart a stopped host; installation does not configure a service or schedule.
