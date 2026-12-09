#!/usr/bin/env python3
"""
Stdio MCP server (JSON-RPC 2.0) exposing ObsidianWorkflowEngine tools to Jcode.
Supports newline-delimited JSON-RPC (MCP stdio standard) and Content-Length framing.
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path
from typing import Any

# Allow running directly by path without PYTHONPATH setup
sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import ObsidianWorkflowEngine

SERVER_INFO = {
    "name": "obsidian-workflow",
    "version": "1.0.0",
}

PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_workflows",
        "description": "List workflows, modules (M1-M7), playbooks, templates, canvases, and runs in the Obsidian Agentic Workflows vault.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Filter: all (default), core, modules, playbooks, reference, templates, runs, canvases, vault.",
                    "default": "all",
                }
            },
        },
    },
    {
        "name": "read_workflow",
        "description": "Read an Obsidian workflow doc, module, or template by alias (hub, cloud, local, runbook, atlas, playbooks, m1..m7) or filename/path. Supports section extraction and max_chars cap.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Alias (e.g. hub, cloud, local, runbook, m3) or file name/path."},
                "section": {"type": "string", "description": "Optional heading substring to extract only one section."},
                "max_chars": {"type": "integer", "description": "Optional max characters to return (0 = full)."},
            },
            "required": ["target"],
        },
    },
    {
        "name": "get_playbook",
        "description": "Fetch a copy-paste prompt playbook (1..8) from Prompt Library - Copy-Paste Playbooks.md by number or keyword, or 'list' to see all 8 playbooks.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Playbook number (1..8), keyword (interview, research, plan, fic, qa, compound, xml, ralph), or 'list'."}
            },
            "required": ["query"],
        },
    },
    {
        "name": "list_runs",
        "description": "List Agent Run notes from Agentic Workflows/Runs/ with YAML frontmatter metrics and live aggregated KPIs (First-Pass QA Rate, avg Cache Hit %, Local Offload Ratio, Smart-Zone compliance, total USD cost).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "profile": {"type": "string", "description": "Optional filter: full-cloud-agent or local-model-lean."},
                "status": {"type": "string", "description": "Optional filter: planned, running, completed, escalated, rolled_back, failed."},
                "limit": {"type": "integer", "description": "Max runs to return (default 20).", "default": 20},
            },
        },
    },
    {
        "name": "create_run",
        "description": "Create a new Run Note in Obsidian Agentic Workflows/Runs/ from the Cloud or Local template with auto-generated run_id and dashboard-compatible YAML frontmatter.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Short task title."},
                "profile": {"type": "string", "enum": ["full-cloud-agent", "local-model-lean"], "default": "full-cloud-agent"},
                "goal": {"type": "string", "description": "1-2 sentence goal."},
                "risk_tier": {"type": "string", "enum": ["L0", "L1", "L2", "L3"]},
                "autonomy_level": {"type": "string", "enum": ["A1", "A2", "A3", "A4"]},
                "model_primary": {"type": "string", "description": "Primary model name."},
                "target_files": {"type": "array", "items": {"type": "string"}, "description": "Target files (especially for local XML contract)."},
                "done_command": {"type": "string", "description": "Verification shell command."},
                "git_checkpoint": {"type": "string", "description": "Short git SHA rollback checkpoint."},
                "budget_cap_usd": {"type": "number", "description": "Budget cap in USD for Cloud runs."},
            },
            "required": ["title"],
        },
    },
    {
        "name": "update_run",
        "description": "Update YAML frontmatter telemetry fields (status, tokens_input, tokens_cached, tokens_output, tokens_total, cache_hit_pct, cost_usd, duration_min, retries, qa_verdict, smart_zone_ok, escalated_to_cloud) and/or append markdown notes to an existing Run Note.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "run_id_or_file": {"type": "string", "description": "Run ID (e.g. RUN-2026-1126-001) or filename."},
                "updates": {"type": "object", "description": "Key-value YAML frontmatter fields to update."},
                "append_markdown": {"type": "string", "description": "Markdown block to append to the Run Note body."},
            },
            "required": ["run_id_or_file"],
        },
    },
    {
        "name": "create_spec",
        "description": "Create a new RPI Spec & Plan note in Obsidian Agentic Workflows/Specs/ from Template - Spec & RPI Artifacts.md.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Feature or task title."},
                "objective": {"type": "string", "description": "Core objective."},
                "risk_tier": {"type": "string", "enum": ["L0", "L1", "L2", "L3"], "default": "L2"},
                "constraints": {"type": "array", "items": {"type": "string"}},
                "non_goals": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["title"],
        },
    },
    {
        "name": "read_canvas",
        "description": "Parse an Obsidian .canvas file (alias 'cloud' or 'local', or filename) into structured nodes and directed edges.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "canvas_name": {"type": "string", "description": "Canvas alias ('cloud', 'local') or filename."}
            },
            "required": ["canvas_name"],
        },
    },
    {
        "name": "search_vault",
        "description": "Search Obsidian notes and return file:line anchors (Smart-Zone friendly).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Literal search text (case-insensitive)."},
                "scope": {"type": "string", "enum": ["workflows", "vault"], "default": "workflows"},
                "max_hits": {"type": "integer", "default": 20},
            },
            "required": ["query"],
        },
    },
    {
        "name": "append_compound_lesson",
        "description": "Log a Compound Engineering lesson/rule into Obsidian Agentic Workflows/Compound Lessons.md and optionally link it to a Run Note.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "lesson": {"type": "string", "description": "Concise technical lesson or guardrail rule."},
                "category": {"type": "string", "default": "rule", "description": "Category tag (e.g. rule, gotcha, finops, security, eval)."},
                "run_id": {"type": "string", "description": "Optional Run ID to cross-link."},
            },
            "required": ["lesson"],
        },
    },
    {
        "name": "validate_workflows",
        "description": "Validate Obsidian Agentic Workflows integrity: YAML frontmatter, broken wikilinks, Canvas JSON, and Bases dashboard file.",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
]


class MCPServer:
    def __init__(self) -> None:
        self.engine = ObsidianWorkflowEngine()
        self.use_content_length = False

    def dispatch_tool(self, name: str, args: dict[str, Any]) -> Any:
        fn = getattr(self.engine, name, None)
        if fn is None or name.startswith("_"):
            raise ValueError(f"Unknown tool: {name}")
        return fn(**args)

    def handle_request(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method")
        req_id = msg.get("id")
        params = msg.get("params") or {}

        # Notifications have no id -> no response
        if req_id is None:
            return None

        try:
            if method == "initialize":
                client_proto = params.get("protocolVersion") or PROTOCOL_VERSION
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": client_proto,
                        "capabilities": {"tools": {}},
                        "serverInfo": SERVER_INFO,
                    },
                }
            if method == "ping":
                return {"jsonrpc": "2.0", "id": req_id, "result": {}}
            if method == "tools/list":
                return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
            if method == "tools/call":
                tool_name = params.get("name", "")
                tool_args = params.get("arguments") or {}
                result = self.dispatch_tool(tool_name, tool_args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}
                        ],
                        "isError": False,
                    },
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        except Exception as exc:
            if method == "tools/call":
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {"type": "text", "text": json.dumps({"error": str(exc)}, ensure_ascii=False)}
                        ],
                        "isError": True,
                    },
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": str(exc), "data": traceback.format_exc(limit=3)},
            }

    def _read_message(self) -> dict[str, Any] | None:
        stdin = sys.stdin.buffer
        while True:
            line = stdin.readline()
            if not line:
                return None
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.lower().startswith(b"content-length:"):
                self.use_content_length = True
                length = int(stripped.split(b":", 1)[1].strip())
                # Read remaining header lines until empty line
                while True:
                    hdr = stdin.readline()
                    if not hdr or hdr in (b"\r\n", b"\n"):
                        break
                payload = stdin.read(length)
                if not payload:
                    return None
                return json.loads(payload.decode("utf-8"))
            return json.loads(stripped.decode("utf-8"))

    def _write_message(self, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        out = sys.stdout.buffer
        if self.use_content_length:
            out.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
        else:
            out.write(raw + b"\n")
        out.flush()

    def serve_forever(self) -> None:
        while True:
            try:
                msg = self._read_message()
            except Exception as exc:
                sys.stderr.write(f"[obsidian-workflow] parse error: {exc}\n")
                sys.stderr.flush()
                continue
            if msg is None:
                break
            resp = self.handle_request(msg)
            if resp is not None:
                self._write_message(resp)


if __name__ == "__main__":
    MCPServer().serve_forever()
