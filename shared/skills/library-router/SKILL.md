---
name: library-router
description: Search, inspect, and load any of 1,240+ skills, 380+ plugin commands, 460+ agent personas, and 48 plugins on demand without bloating the system prompt.
---

# On-Demand Skill, Command & Plugin Router

Only core skills are preloaded in the system prompt so context stays fast and clean (especially for local models).
All **1,240+ skills**, **383+ plugin commands**, **460+ agent personas**, and **48 plugins** remain indexed and ready via `jcode-kit`:

## Commands (run via `bash`)

- **Search**: `jcode-kit search "<keywords>" [--type skill|command|agent|plugin] [--limit 5]`
- **Load compact instructions**: `jcode-kit show <name> [--max-chars 2500]`
- **Pin natively into current workspace** (enables `/name` and `skill_manage`):
  `jcode-kit pin <name>`
- **Unpin when done**: `jcode-kit unpin <name>` (or `--all`)
- **Rebuild index after adding new skills/plugins**: `jcode-kit index`

## Rules

1. Do **not** search or load skills for simple, direct questions or obvious edits.
2. When a task genuinely needs domain expertise (e.g. FastAPI, Rust fuzzing, Kubernetes, PostgreSQL optimization, plugin commands), run `jcode-kit search` first, then `jcode-kit show <name>` once.
