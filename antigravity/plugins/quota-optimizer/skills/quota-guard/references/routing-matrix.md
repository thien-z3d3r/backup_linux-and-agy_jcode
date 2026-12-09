# Model, Effort, and Tool Routing Matrix

## Subagent & Worker Model Selection

| Task Shape | `agy` Mechanism | Recommended Tier |
| :--- | :--- | :--- |
| Find definitions, count matches, extract JSON/log fields | `run_command` (`rg`, `python3`) | Zero model tokens |
| Summarize a single large file (>300 lines) or test output | `invoke_subagent(..., Model="flash_lite")` | `flash_lite` |
| Survey >3 files or unfamiliar module architecture | `invoke_subagent(TypeName="research", Model="flash")` | `flash` |
| Fan-out across 5+ independent files/checks | `run_workflow` | Scripted fan-out |
| Design, tricky concurrency/security fixes, final sign-off | Main coordinator or `Model="inherit"` | Primary model |

## CLI Session Knobs (`agy`)

- Routine edits / scripts: `agy --effort low` or `agy --effort medium`
- Focused single-task runs without dynamic skill injection overhead: `agy --no-auto-skills -p "..."`
- Disable unused MCP servers or plugins (`agy plugin disable <name>`) to shrink the Turn-0 system prompt.

## Read & Output Caps

- `read_file`: Slice `<= 150` lines around the match from `rg -n`.
- `run_command`: Prefer `--stat`, `-q`, `--oneline -n 20`, or `| head -n 60` / `| tail -n 60`.
- `git`: Inspect `git diff --stat` before reading specific file hunks with `git diff <path>`.
