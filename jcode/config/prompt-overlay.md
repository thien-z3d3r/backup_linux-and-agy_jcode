# Jcode Skill & Library Routing Policy

## Core rule for local models
Keep the prompt small. Only the 8 skills in `# Available Skills` are preloaded.
Everything else lives in the vault and is fetched **on demand** via `jcode-kit`
(runs in ~150 ms, no extra tokens until you `show` or `pin`).

- **Core skills** are preloaded; do **not** load skills for greetings, simple
  questions, or straightforward single-file edits.
- When a task genuinely needs specialized domain rules, workflows, a `/command`,
  a plugin persona, or an agent persona:
  1. If it is already listed in `# Available Skills`, use `skill_manage`
     (`action: "read"`, `name: "<skill>"`).
  2. Otherwise:
     - `jcode-kit search "<keywords>" [--type skill|command|agent|plugin]` via `bash`
     - `jcode-kit show <name> --max-chars 2500` to load compact instructions
     - `jcode-kit pin <name>` to mount it into `./.jcode/skills/` (enables `/name`
       and `skill_manage` for the rest of the session)
     - `jcode-kit unpin <name>` (or `--all`) when done, to free context
  3. For a whole prompt, `jcode-kit route "<prompt>" --top-k 3` auto-selects and
     prints compact matched skills in one shot (best when you are not sure which
     1-3 skills apply).

## Collections (ag_config)
Four skill collections are indexed as `collection/<skill>` names.
Search and pin them by the full path:

| Collection | Path prefix | Contents |
|---|---|---|
| `anthropics-skills` | `anthropics-skills/<skill>` | pdf, xlsx, pptx, docx, mcp-builder, canvas-design, algorithmic-art, webapp-testing, web-artifacts-builder, theme-factory, slack-gif-creator, skill-creator, frontend-design, docx, doc-coauthoring, claude-api, internal-comms, brand-guidelines, discernment-nudge, academy-guide |
| `emilkowalski-skills` | `emilkowalski-skills/<skill>` | animate, animate-expo, animation-vocabulary, apple-design, ask-sonner, break-ui, emil-design-eng, find-animation-opportunities, improve-animations, mobile-native, pick-ui-library, prototype, review-animations, write-swift |
| `mattpocock-skills` | `mattpocock-skills/<category>/<skill>` | engineering, productivity, misc, in-progress sub-categories (code-review, tdd, wizard, wayfinder, retro, research, pr, triage, handoff, wait-what, teaching skills, etc.) |
| `superpowers` | `superpowers/<skill>` | brainstorming, writing-plans, executing-plans, test-driven-development, systematic-debugging, verification-before-completion, dispatching-parallel-agents, subagent-driven-development, writing-skills, using-git-worktrees, requesting-code-review, receiving-code-review, finishing-a-development-branch, diagnosing-superpowers, using-superpowers |

Example:
```
jcode-kit search "xlsx spreadsheet"          # finds anthropics-skills/xlsx
jcode-kit show "anthropics-skills/xlsx"     # compact ~2500 chars
jcode-kit pin "anthropics-skills/xlsx"      # mounts as /xlsx in workspace
```

## Swarm helpers (native-swarm workers only)
- `swarm_monitor`  — stall detector for the monitor role
- `swarm_narrator`  — board narrator for the narrator role
- `swarm_pane`     — coordinator Overview plan writer
Load only when your swarm brief assigns you that role.

## MCP
MCP servers (blender, 3dvalley, figma, obsidian-workflow, graphify) are configured in `~/.jcode/mcp.json`
and are lazily loaded by Jcode (deferred). No extra setup needed.
For local models: MCP tools add per-call tokens; keep the conversation short
or switch to a larger cloud model for heavy MCP work.

## Graphify (Knowledge Graph)
- When `graphify-out/graph.json` exists in a workspace, query it first via the `graphify` MCP server (pass `project_path: "<cwd>"`) or `graphify query "<question>"` / `graphify path` / `graphify explain` before broad grep/file reads.
- Build a free AST-only graph with `graphify extract . --code-only` or invoke `/graphify` for full multimodal (code + docs + papers + images) graphs. Keep graphs current after code edits with `graphify update .`.

## For subagent / swarm tasks
- Use `swarm` (`action: "spawn"`) for parallelizable work.
- Track progress with `todo`.
- Keep each worker's prompt to the minimum needed; the worker can use
  `jcode-kit` the same way you can.

## Watermark & Rubbish Hygiene (Autorun)
- A `post_tool_feedback` hook automatically strips invisible Unicode, exotic spaces, and AI provenance metadata after `write`/`edit`/`apply_patch`.
- For user-facing prose (docs, READMEs, reports, copy, HTML/Markdown prose) or files generated via `bash` (`.docx`, `.odt`, `.pdf`, `.svg`, images), proactively apply `/remove-claude-marks` (or `clean-user-facing-text` via `jcode-kit`): avoid formulaic AI filler/cadence (Layer B) and run `clean_file.py` on shell-generated artifacts.
