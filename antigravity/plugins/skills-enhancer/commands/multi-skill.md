---
description: Run a task with multiple skills activated simultaneously from the 10k+ catalog
argument-hint: <skill1> <skill2> ... <task prompt>
allowed-tools: [run_command, view_file]
---

# Multi-Skill Runner

The user has invoked `/multi-skill` with the following arguments:
$ARGUMENTS

## Instructions
1. Parse the skill names and the task prompt from the arguments.
2. For each skill named, check `~/.gemini/config/skills_catalog.json` or run `agy-skills --search <name>` to locate its `SKILL.md`.
3. Read each skill's instructions.
4. Execute the user's task prompt strictly adhering to the combined rules and patterns of all specified skills.
