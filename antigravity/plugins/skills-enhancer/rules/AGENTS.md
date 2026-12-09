# Dynamic 10k+ Skills Engine & Multi-Slash Guidelines

## Overview
Antigravity (agy) is enhanced with a 2-tier Dynamic Skills Context Engine capable of indexing, searching, and projecting from a catalog of over 10,000+ skills without hitting static context limits or budget truncation.

## Injected Skill Blocks
When skills are dynamically loaded by the CLI wrapper or sub-commands, they are injected into prompts using the `<active_skills>` XML structure:
- `<active_skills type="Explicitly Invoked Skills">`: Contains full instructions for multiple skills specified via `/slash` commands (e.g., `/tdd /clean-code`).
- `<active_skills type="Automatically Selected Context Skills">`: Contains full instructions for skills auto-selected based on prompt and task analysis.

Whenever you see `<active_skills>`, treat those skill guidelines as strictly active and binding for the task, following all instructions within each `<skill name="...">` block.

## Accessing Any of the 10,000+ Skills On-Demand
If a user references a skill that is not visible in the initial static prompt list, or asks to load additional skills:
1. The full catalog of 10,000+ skills is indexed in `~/.gemini/config/skills_catalog.json`.
2. You can query the index via CLI tool `agy-skills --search <term>` or `agy-skills --auto "<prompt>"`.
3. To view a skill's full instructions, look up its `path` in the catalog and read the file.
4. You can also re-index or check catalog stats via `agy-skills --stats` and `agy-skills --index`.
