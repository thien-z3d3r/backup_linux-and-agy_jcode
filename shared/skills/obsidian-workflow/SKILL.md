---
name: obsidian-workflow
description: Work directly with Obsidian Agentic Workflows from Jcode via the obsidian-workflow MCP server and obsidian-wf CLI. List/read workflows, modules (M1-M7), playbooks (1-8), and canvases; create and update Run Notes or RPI specs synced to Agent Runs Dashboard.base; check live KPIs; log Compound lessons; and validate vault integrity.
allowed-tools: mcp, bash, read, write
version: 1.0
---

# Obsidian Workflow Plugin (`/obsidian-workflow`)

Use this skill whenever the user wants to run, inspect, track, or validate workflows stored in `/home/skadi/Documents/Obsidian Vault/Agentic Workflows/` directly from Jcode.

## Two Interfaces (Pick Based on Model Tier)

1. **Cloud / Frontier models (MCP)**: Use the `mcp` tool with `server: "obsidian-workflow"`.
   - First call `mcp` with `action: "search", server: "obsidian-workflow"` if schemas are not yet loaded, then `action: "call"`.
2. **Local 7B-14B models (CLI, 0 MCP schema overhead)**: Use `obsidian-wf` via `bash`.
   - Same engine, same vault, same JSON/markdown output.

## Available Operations

| Goal | MCP Tool (`server: "obsidian-workflow"`) | CLI (`obsidian-wf`) |
|---|---|---|
| Browse workflows, modules, runs, canvases | `list_workflows` (`category`: `all`/`core`/`modules`/`playbooks`/`templates`/`runs`/`canvases`/`vault`) | `obsidian-wf list [category]` |
| Read doc or module (by alias `hub`, `cloud`, `local`, `runbook`, `atlas`, `m1`..`m7`) | `read_workflow` (`target`, `section`, `max_chars`) | `obsidian-wf read <target> [--section ...] [--max-chars 2500]` |
| Pull copy-paste Playbook 1..8 | `get_playbook` (`query`: `1`..`8`, keyword, or `list`) | `obsidian-wf playbook <1..8\|keyword\|list>` |
| Inspect Runs + live KPI summary | `list_runs` (`profile`, `status`, `limit`) | `obsidian-wf runs [--profile ...] [--status ...]` |
| Start a new Cloud or Local Run Note | `create_run` (`title`, `profile`, `goal`, `risk_tier`, `target_files`, `done_command`, `git_checkpoint`) | `obsidian-wf new-run "<title>" --profile local-model-lean --goal "..."` |
| Update Run telemetry or append summary | `update_run` (`run_id_or_file`, `updates`, `append_markdown`) | `obsidian-wf update-run <run_id> --set status=completed --set qa_verdict=PASS` |
| Start a new RPI Spec & Plan note | `create_spec` (`title`, `objective`, `risk_tier`, `constraints`, `non_goals`) | `obsidian-wf new-spec "<title>" --objective "..."` |
| Read `.canvas` pipeline graph (`cloud` or `local`) | `read_canvas` (`canvas_name`) | `obsidian-wf canvas <cloud\|local>` |
| Search notes with `file:line` anchors | `search_vault` (`query`, `scope`: `workflows`\|`vault`) | `obsidian-wf search "<query>" [--scope vault]` |
| Log a Stage 9 / Compound lesson | `append_compound_lesson` (`lesson`, `category`, `run_id`) | `obsidian-wf lesson "<text>" --category rule --run-id <id>` |
| Validate YAML, wikilinks, Canvas JSON, Bases | `validate_workflows` | `obsidian-wf validate` |

## Standard Flow Inside Jcode

1. **Start a workflow run**:
   - Record rollback SHA (`git rev-parse --short HEAD` if inside a git repo).
   - Call `create_run` (`profile: "full-cloud-agent"` or `"local-model-lean"`). For complex features, also call `create_spec`.
   - Pull the needed prompt template with `get_playbook` (for example `1` for Harper Reed spec interview, `4` for FIC compaction, `5` for fresh-context QA, `7` for Local XML contract).
2. **During execution**:
   - Keep context inside Smart Zone: pass `section` and `max_chars` when calling `read_workflow`.
   - On completion or escalation, call `update_run` with final `status`, `tokens_input`, `tokens_cached`, `tokens_output`, `cost_usd`, `duration_min`, `retries`, `qa_verdict`, and `append_markdown` for the Executive Summary or 5-Line Local Card. `tokens_total` and `cache_hit_pct` are auto-computed when component counts are supplied.
3. **Close the loop**:
   - Call `append_compound_lesson` when a reusable repo gotcha or guardrail rule surfaces.
   - Check `list_runs` weekly to review First-Pass QA Rate, Cloud Cache Hit %, and Local Offload Ratio.
