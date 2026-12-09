# Quota Optimizer (Active)

Keep `agy` token and high-tier model quota tight:
- **Route**: Run `quota-guard` skill for multi-step work, large codebases, or subagent/swarm dispatch (delegate read-heavy discovery to `flash_lite`/`flash` subagents or `run_workflow`).
- **Audit**: Run `quota-audit` skill when measuring session token burn, cache hits, or `AGENTS.md`/plugin bloat.
- **Compact**: Run `quota-compact` skill before phase transitions or when context exceeds ~60k tokens.
