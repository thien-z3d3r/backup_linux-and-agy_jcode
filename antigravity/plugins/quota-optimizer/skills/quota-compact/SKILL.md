---
name: quota-compact
description: Execute strategic phase-boundary compaction (/compact) in agy with a minimal, lossless state handoff summary.
---

# Quota Compact

Compact at logical phase boundaries so cumulative `cache_read_tokens` stay small without losing task state.

## When to Compact

Compact immediately when any holds:
- Transitioning from **discovery/research -> implementation**, or **implementation -> verification**.
- Current session `cache_read_tokens` exceeds ~60,000 tokens or >25 tool calls have accumulated.
- A milestone is verified and a separate sub-task begins.

Never compact mid-edit before saving/verifying the current atomic change.

## Handoff Checklist

Before suggesting or running `/compact`, preserve only these 4 facts in a concise summary (<15 lines):
1. **Goal & constraints**: One-line objective + non-negotiable rules.
2. **Files modified/verified**: Exact file paths and symbol names changed.
3. **Current state**: Last passing/failing check command and exact outcome.
4. **Next atomic step**: Exact next file/command to execute after compaction.
