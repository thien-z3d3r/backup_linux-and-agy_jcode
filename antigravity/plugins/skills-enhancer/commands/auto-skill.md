---
description: Automatically analyze task prompt, select the top matching skills from the 10k+ catalog, and apply them
argument-hint: <task prompt>
allowed-tools: [run_command, view_file]
---

# Auto-Skill Analyzer & Executor

The user has invoked `/auto-skill` with the following task prompt:
$ARGUMENTS

## Instructions
1. Run `agy-skills --auto "$ARGUMENTS"` to determine the top scoring skills from the 10k+ catalog.
2. Read the instructions for the auto-selected skills.
3. Inform the user which skills were selected and why.
4. Execute the task following those selected skills' standards.
