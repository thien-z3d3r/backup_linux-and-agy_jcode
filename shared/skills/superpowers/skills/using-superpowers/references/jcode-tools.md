# Jcode Tool Mapping

Skills speak in actions ("dispatch a subagent", "create a todo", "read a file", "invoke a skill"). In Jcode, these resolve to the native tools below.

| Action skills request | Jcode equivalent |
|-----------------------|------------------|
| Read a file | `read` (`file_path`, `start_line`, `limit`) |
| Create a new file | `write` (`file_path`, `content`) |
| Edit a file | `edit` (`file_path`, `edits` / `old_string`, `new_string`), `replace`, or `apply_patch` |
| Run a shell command | `bash` (`command`, `intent`) |
| Search file contents | `agentgrep` (`query`, `path`, `glob`, `type`) |
| Find files by name | `agentgrep` (`mode: "find"`, `query`) or `ls` |
| Fetch a URL | `webfetch` (`url`) |
| Search the web | `websearch` (`query`) |
| Invoke / load a skill | `skill_manage` (`action: "read"`, `name: "<skill-name>"`) or `read` on `<path>/SKILL.md` |
| Dispatch a subagent | `swarm` (`action: "spawn"`, `label: "...", `prompt: "..."`) |
| Task tracking ("create a todo", "mark complete") | `todo` (`todos: [...]`, `plan: {...}`, `goals: [...]`) |

## Skill loading in Jcode

Jcode discovers skills installed in `~/.jcode/skills/` (and `~/.agents/skills/`). To load or view a skill, use `skill_manage` with `action: "read"` and `name: "<skill-name>"`, or use the `read` tool directly on the skill's `SKILL.md` file (e.g. `~/.agents/skills/<skill-name>/SKILL.md`).

## Subagent dispatch

When a skill directs to dispatch a subagent (such as in `subagent-driven-development` or `dispatching-parallel-agents`):
- Call `swarm` with `action: "spawn"`, providing a descriptive `label` and the filled prompt.
- To communicate with workers or monitor tasks, use the `swarm` tool actions (`message`, `status`, `task_graph`, `run_plan`).
