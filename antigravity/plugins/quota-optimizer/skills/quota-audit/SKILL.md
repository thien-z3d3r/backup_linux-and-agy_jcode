---
name: quota-audit
description: Measure actual agy session token burn, prompt cache hit rate, tool token spikes, and always-on AGENTS.md/plugin context bloat.
---

# Quota Audit

Measure real token usage and static context load before tuning `agy` configs or rules.

## Steps

1. Run the bundled read-only auditor:
   ```bash
   python3 /home/skadi/.gemini/config/plugins/quota-optimizer/scripts/quota_audit.py --sessions 10
   ```
   (Pass `--json` for structured output or `--static-only` to check config load alone.)

2. Inspect the two sections reported:
   - **Static Always-On Context Load**: Byte/token footprint of `AGENTS.md`, `GEMINI.md`, and plugin `rules/*.md` files sent on every turn.
   - **Recent Session Telemetry**: Per-session `uncached_input_tokens`, `cache_read_tokens`, `cache_hit_pct`, `output_tokens`, and top token-spike steps (`+uncached_in` with triggering tool names).

3. Recommend concrete, verified cuts based strictly on observed numbers:
   - **Near-duplicate rules** (e.g., `AGENTS.md` and `GEMINI.md` >70% overlap): consolidate into one file or symlink so rules are not injected twice per turn.
   - **Heavy plugin rules / unused plugins**: disable unused plugins with `agy plugin disable <name>`.
   - **High uncached spikes**: identify which tool calls dumped large files/logs and apply `quota-guard` bounds.
   - **Low cache hit or high step count**: apply `quota-compact` at phase boundaries.
