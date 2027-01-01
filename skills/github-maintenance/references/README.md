# GitHub maintenance

github-summary collects changes and source evidence. github-maintenance consumes that same-run inventory to perform authorized code, test, configuration, build and documentation repairs and repository closeout. The complete package includes branch, PR, issue and CI closeout rules and returns object-level outcomes.

Reuse the summary and refresh changed objects before mutation. Review existing unfinished work even without new pushes. Read-only requests produce a preview. Install the full package and read the [skill entry](../SKILL.md). Documentation moves use the [specialized guide](docs-maintenance.md).

Read [source closeout](source-closeout.md) for branch destinations, unfinished drafts and authorized release follow-through. Compare against the actual receiving branch, verify whether a clean old checkout is still in use, and keep candidate archival separate from final adoption. Use the bundled closeout rules for exact checks with the available GitHub tools or CLI. No separate cleanup skill is required.

For scoped GET-only inventory with durable checkpoints, use `python scripts/maintenance_scan.py --config CONFIG.json --output TASK_OUTPUT --cutoff ISO_WITH_TIMEZONE --previous-receipt PREVIOUS.json` from the skill directory. See [stable reads and checkpoints](stable-read.md) for the JSON configuration, explicit initialization, legacy receipt mapping and retry boundaries. Python 3.10+ and an authenticated GitHub CLI are required. Successful reads are reused within the same window; failed details stay pending. Reading an object is not acceptance, and no production mutation transport or scheduler change is included.

Legacy github-cleanup requests can be handled by this closeout workflow after the complete Maintenance package is adopted. This wording does not register a host-level alias or disable an already installed Cleanup skill. Migrate old callers and discovery entries only within the separately authorized adoption scope; retain recovery copies and keep unrelated cleanup tools untouched.
