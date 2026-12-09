#!/usr/bin/env python3
"""
CLI companion for the Obsidian Workflow plugin (`obsidian-wf`).
Zero MCP token overhead; ideal for terminal use and Local 7B models.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import ObsidianWorkflowEngine


def _print(data: Any, as_json: bool = False) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    if isinstance(data, dict) and "content" in data and len(data) <= 6:
        if data.get("path"):
            print(f"# {data['path']}")
        print(data["content"])
        return
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main() -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Always output raw JSON")

    parser = argparse.ArgumentParser(prog="obsidian-wf", description="Obsidian Agentic Workflows CLI")
    parser.add_argument("--json", action="store_true", default=False, help="Always output raw JSON")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", parents=[common], help="List workflows, modules, playbooks, templates, runs, canvases")
    p_list.add_argument("category", nargs="?", default="all")

    p_read = sub.add_parser("read", parents=[common], help="Read a workflow note by alias or name")
    p_read.add_argument("target")
    p_read.add_argument("--section", default=None)
    p_read.add_argument("--max-chars", type=int, default=0)

    p_pb = sub.add_parser("playbook", parents=[common], help="Get copy-paste playbook (1..8, keyword, or list)")
    p_pb.add_argument("query", nargs="?", default="list")

    p_runs = sub.add_parser("runs", parents=[common], help="List Agent Run notes + live KPI summary")
    p_runs.add_argument("--profile", default=None)
    p_runs.add_argument("--status", default=None)
    p_runs.add_argument("--limit", type=int, default=20)

    p_new = sub.add_parser("new-run", parents=[common], help="Create a new Run Note from Cloud or Local template")
    p_new.add_argument("title")
    p_new.add_argument("--profile", choices=["full-cloud-agent", "local-model-lean"], default="full-cloud-agent")
    p_new.add_argument("--goal", default="")
    p_new.add_argument("--risk", dest="risk_tier", default=None)
    p_new.add_argument("--autonomy", dest="autonomy_level", default=None)
    p_new.add_argument("--model", dest="model_primary", default=None)
    p_new.add_argument("--files", nargs="*", dest="target_files", default=None)
    p_new.add_argument("--done-cmd", dest="done_command", default="")
    p_new.add_argument("--sha", dest="git_checkpoint", default="")
    p_new.add_argument("--budget", type=float, dest="budget_cap_usd", default=None)

    p_upd = sub.add_parser("update-run", parents=[common], help="Update frontmatter/body of an existing Run Note")
    p_upd.add_argument("run_id")
    p_upd.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="Update frontmatter key=value")
    p_upd.add_argument("--append", default=None, help="Append markdown note")

    p_spec = sub.add_parser("new-spec", parents=[common], help="Create a new RPI Spec & Plan note")
    p_spec.add_argument("title")
    p_spec.add_argument("--objective", default="")
    p_spec.add_argument("--risk", dest="risk_tier", default="L2")

    p_canvas = sub.add_parser("canvas", parents=[common], help="Parse an Obsidian .canvas file (cloud, local, or name)")
    p_canvas.add_argument("name")

    p_search = sub.add_parser("search", parents=[common], help="Search Obsidian notes with file:line anchors")
    p_search.add_argument("query")
    p_search.add_argument("--scope", choices=["workflows", "vault"], default="workflows")
    p_search.add_argument("--max-hits", type=int, default=20)

    p_lesson = sub.add_parser("lesson", parents=[common], help="Append a Compound Engineering lesson")
    p_lesson.add_argument("text")
    p_lesson.add_argument("--category", default="rule")
    p_lesson.add_argument("--run-id", default=None)

    sub.add_parser("validate", parents=[common], help="Validate YAML, wikilinks, Canvas JSON, and Bases files")

    args = parser.parse_args()
    eng = ObsidianWorkflowEngine()

    if args.cmd == "list":
        _print(eng.list_workflows(args.category), args.json)
    elif args.cmd == "read":
        _print(eng.read_workflow(args.target, section=args.section, max_chars=args.max_chars), args.json)
    elif args.cmd == "playbook":
        _print(eng.get_playbook(args.query), args.json)
    elif args.cmd == "runs":
        _print(eng.list_runs(profile=args.profile, status=args.status, limit=args.limit), args.json)
    elif args.cmd == "new-run":
        _print(
            eng.create_run(
                title=args.title,
                profile=args.profile,
                goal=args.goal,
                risk_tier=args.risk_tier,
                autonomy_level=args.autonomy_level,
                model_primary=args.model_primary,
                target_files=args.target_files,
                done_command=args.done_command,
                git_checkpoint=args.git_checkpoint,
                budget_cap_usd=args.budget_cap_usd,
            ),
            args.json,
        )
    elif args.cmd == "update-run":
        updates: dict[str, Any] = {}
        for item in args.set:
            if "=" not in item:
                parser.error(f"Invalid --set '{item}', expected KEY=VALUE")
            k, v = item.split("=", 1)
            updates[k.strip()] = eng._parse_scalar(v)
        _print(eng.update_run(args.run_id, updates=updates or None, append_markdown=args.append), args.json)
    elif args.cmd == "new-spec":
        _print(eng.create_spec(args.title, objective=args.objective, risk_tier=args.risk_tier), args.json)
    elif args.cmd == "canvas":
        _print(eng.read_canvas(args.name), args.json)
    elif args.cmd == "search":
        _print(eng.search_vault(args.query, scope=args.scope, max_hits=args.max_hits), args.json)
    elif args.cmd == "lesson":
        _print(eng.append_compound_lesson(args.text, category=args.category, run_id=args.run_id), args.json)
    elif args.cmd == "validate":
        res = eng.validate_workflows()
        _print(res, args.json)
        return 0 if res.get("ok") else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
