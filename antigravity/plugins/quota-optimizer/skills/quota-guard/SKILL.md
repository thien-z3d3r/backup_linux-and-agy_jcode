---
name: quota-guard
description: Optimize agy token and model-tier quota during multi-step coding, codebase discovery, log parsing, or subagent/swarm orchestration.
---

# Quota Guard

Minimize uncached input growth, cumulative context replay, and high-tier model burn in `agy`.

## 1. Route Work to the Cheapest Capable Tier

1. **Deterministic local tools first**: Run `rg -n`, `python3`, `jq`, or `git diff --stat` instead of model reasoning over raw files.
2. **Subagent model tiering (`invoke_subagent`)**:
   - Use `Model="flash_lite"` for single-purpose extraction, log summarization, or listing symbols/files.
   - Use `Model="flash"` for multi-file codebase surveys (`research`) or bounded implementation checks.
   - Reserve `inherit` / `pro` for architectural decisions, non-trivial multi-file synthesis, and final verification.
3. **Fan-out over code, not coordinators**: Use `run_workflow` for >3 independent file/module checks instead of holding all results in the main conversation.
4. For exact tiering thresholds and CLI flags (`--model`, `--effort`), read [routing-matrix.md](./references/routing-matrix.md).

## 2. Keep Per-Step Context Bounded

1. **Locate before reading**: Search with `rg -n` first; pass `StartLine`/`EndLine` (`<= 150` lines) to `read_file`.
2. **Cap noisy shell output**: Pipe logs, test suites, or large diffs through `| tail -n 60`, `--stat`, or targeted test filters (`pytest -q path::test`).
3. **Batch independent calls**: Issue independent `read_file` or `run_command` calls in parallel; chain dependent shell checks with `&&` in one command.
4. **Stop retry loops early**: After two consecutive failures on the same command/edit, diagnose the root cause before issuing another tool call.

## 3. Protect Prompt Cache & Phase Boundaries

1. **Group similar work** in consecutive steps so the cached prefix stays warm.
2. **Compact at phase boundaries** (after discovery, before implementation; after milestone, before verification) using the `quota-compact` skill.
