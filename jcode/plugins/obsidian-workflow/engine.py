#!/usr/bin/env python3
"""
Core engine for the Obsidian Workflow plugin for Jcode.
Pure Python 3 standard library (zero external dependencies, fast cold start).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any

DEFAULT_VAULT = Path("/home/skadi/Documents/Obsidian Vault")
DEFAULT_WORKFLOW_DIR = "Agentic Workflows"

ALIASES: dict[str, str] = {
    "hub": "00 - Agentic Workflow Hub.md",
    "00": "00 - Agentic Workflow Hub.md",
    "cloud": "01 - Full AI Agent Workflow.md",
    "full": "01 - Full AI Agent Workflow.md",
    "01": "01 - Full AI Agent Workflow.md",
    "local": "02 - Local Model Lean Workflow.md",
    "lean": "02 - Local Model Lean Workflow.md",
    "02": "02 - Local Model Lean Workflow.md",
    "runbook": "Production Runbook & Evals Board.md",
    "evals": "Production Runbook & Evals Board.md",
    "m1": "Modules/M1 - Prompt Intake & Context Engineering.md",
    "m2": "Modules/M2 - Dynamic Skill & Tool Routing.md",
    "m3": "Modules/M3 - Token & Quota Optimization Engine.md",
    "m4": "Modules/M4 - Execution, Sandbox & Test-Deploy.md",
    "m5": "Modules/M5 - QA, QC & Verification Gates.md",
    "m6": "Modules/M6 - Telemetry, Audit & Executive Summary.md",
    "m7": "Modules/M7 - Security, Guardrails & Evals Harness.md",
    "playbooks": "Prompts & Playbooks/Prompt Library - Copy-Paste Playbooks.md",
    "prompts": "Prompts & Playbooks/Prompt Library - Copy-Paste Playbooks.md",
    "atlas": "Reference Frameworks/Famous Engineer Frameworks Atlas.md",
    "frameworks": "Reference Frameworks/Famous Engineer Frameworks Atlas.md",
    "dashboard": "Runs/Agent Runs Dashboard.base",
    "cloud-template": "Templates/Template - Agent Run (Full Cloud).md",
    "local-template": "Templates/Template - Agent Run (Local Model).md",
    "spec-template": "Templates/Template - Spec & RPI Artifacts.md",
}

CANVAS_ALIASES: dict[str, str] = {
    "cloud": "Canvases/Full AI Agent Pipeline.canvas",
    "full": "Canvases/Full AI Agent Pipeline.canvas",
    "local": "Canvases/Local Model Lean Pipeline.canvas",
    "lean": "Canvases/Local Model Lean Pipeline.canvas",
}


class ObsidianWorkflowEngine:
    def __init__(
        self,
        vault_path: str | Path | None = None,
        workflow_dir: str | None = None,
    ) -> None:
        raw_vault = vault_path or os.environ.get("OBSIDIAN_VAULT_PATH") or DEFAULT_VAULT
        self.vault = Path(raw_vault).expanduser().resolve()
        self.workflow_subdir = workflow_dir or os.environ.get("OBSIDIAN_WORKFLOW_DIR") or DEFAULT_WORKFLOW_DIR
        self.wf_root = (self.vault / self.workflow_subdir).resolve()

    # ------------------------------------------------------------------
    # Safe path & YAML frontmatter helpers
    # ------------------------------------------------------------------

    def _ensure_within_vault(self, p: Path) -> Path:
        resolved = p.resolve()
        try:
            resolved.relative_to(self.vault)
        except ValueError as exc:
            raise ValueError(f"Path escapes Obsidian vault: {p}") from exc
        return resolved

    @staticmethod
    def _parse_scalar(raw: str) -> Any:
        val = raw.strip()
        if not val:
            return ""
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            return val[1:-1]
        low = val.lower()
        if low == "true":
            return True
        if low == "false":
            return False
        if low in ("null", "none", "~"):
            return None
        if val == "[]":
            return []
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            if not inner:
                return []
            return [ObsidianWorkflowEngine._parse_scalar(x) for x in inner.split(",")]
        if re.fullmatch(r"-?\d+", val):
            return int(val)
        if re.fullmatch(r"-?\d+\.\d+", val):
            return float(val)
        return val

    @staticmethod
    def _format_scalar(val: Any) -> str:
        if isinstance(val, bool):
            return "true" if val else "false"
        if val is None:
            return '""'
        if isinstance(val, int):
            return str(val)
        if isinstance(val, float):
            return f"{val:.2f}" if abs(val) < 1000 and str(val).count(".") else str(val)
        s = str(val)
        if s == "":
            return '""'
        if any(ch in s for ch in (":", "#", "{", "}", "[", "]", "\n")) or s.startswith((" ", "-")) or s.endswith(" "):
            escaped = s.replace("\\", "\\\\").replace('"', '\\"')
            return f'"{escaped}"'
        return s

    @classmethod
    def parse_frontmatter(cls, text: str) -> tuple[dict[str, Any], str]:
        if not text.startswith("---\n"):
            return {}, text
        end_idx = text.find("\n---\n", 4)
        if end_idx == -1:
            if text.endswith("\n---"):
                fm_text = text[4:-4]
                body = ""
            else:
                return {}, text
        else:
            fm_text = text[4:end_idx]
            body = text[end_idx + 5 :]

        data: dict[str, Any] = {}
        current_list_key: str | None = None
        for line in fm_text.splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            list_match = re.match(r"^\s+-\s+(.*)$", line)
            if list_match and current_list_key is not None:
                if not isinstance(data.get(current_list_key), list):
                    data[current_list_key] = []
                data[current_list_key].append(cls._parse_scalar(list_match.group(1)))
                continue

            kv_match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
            if kv_match:
                key = kv_match.group(1)
                raw_val = kv_match.group(2).strip()
                # Strip inline comment outside quotes
                if raw_val and not raw_val.startswith(('"', "'")):
                    raw_val = re.sub(r"\s+#.*$", "", raw_val).strip()
                if raw_val == "":
                    data[key] = []
                    current_list_key = key
                else:
                    data[key] = cls._parse_scalar(raw_val)
                    current_list_key = None
        return data, body

    @classmethod
    def dump_frontmatter(cls, meta: dict[str, Any]) -> str:
        lines = ["---"]
        for k, v in meta.items():
            if isinstance(v, list):
                if not v:
                    lines.append(f"{k}: []")
                else:
                    lines.append(f"{k}:")
                    for item in v:
                        lines.append(f"  - {cls._format_scalar(item)}")
            else:
                lines.append(f"{k}: {cls._format_scalar(v)}")
        lines.append("---")
        return "\n".join(lines) + "\n"

    @staticmethod
    def _slugify(text: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9\s_-]+", "", text).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned[:64] or "Untitled"

    def _resolve_target(self, target: str) -> Path:
        raw = target.strip()
        low = raw.lower()
        if low in ALIASES:
            candidate = self.wf_root / ALIASES[low]
            if candidate.exists():
                return self._ensure_within_vault(candidate)

        # Direct relative to wf_root or vault
        for base in (self.wf_root, self.vault):
            p = base / raw
            if p.exists() and p.is_file():
                return self._ensure_within_vault(p)
            if not raw.endswith(".md"):
                p_md = base / f"{raw}.md"
                if p_md.exists() and p_md.is_file():
                    return self._ensure_within_vault(p_md)

        # Fuzzy match by stem or filename inside wf_root first, then whole vault
        matches: list[Path] = []
        for search_root in (self.wf_root, self.vault):
            if not search_root.exists():
                continue
            for p in sorted(search_root.rglob("*")):
                if not p.is_file() or p.suffix not in (".md", ".canvas", ".base"):
                    continue
                if low == p.stem.lower() or low == p.name.lower():
                    return self._ensure_within_vault(p)
                if low in p.stem.lower() or low in str(p.relative_to(search_root)).lower():
                    matches.append(p)
            if matches:
                return self._ensure_within_vault(matches[0])

        raise FileNotFoundError(f"Workflow note not found: {target}")

    # ------------------------------------------------------------------
    # Tool implementations
    # ------------------------------------------------------------------

    def list_workflows(self, category: str = "all") -> dict[str, Any]:
        if not self.wf_root.exists():
            return {"error": f"Workflow folder not found: {self.wf_root}"}

        cat = category.lower().strip()
        groups: dict[str, list[dict[str, Any]]] = {
            "core": [],
            "modules": [],
            "playbooks": [],
            "reference": [],
            "templates": [],
            "runs": [],
            "canvases": [],
            "other": [],
        }

        for p in sorted(self.wf_root.rglob("*")):
            if not p.is_file() or p.suffix not in (".md", ".canvas", ".base"):
                continue
            rel = p.relative_to(self.wf_root).as_posix()
            entry: dict[str, Any] = {
                "name": p.stem,
                "path": rel,
                "ext": p.suffix,
            }
            if p.suffix == ".md":
                meta, _ = self.parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
                if meta.get("title"):
                    entry["title"] = meta["title"]
                if meta.get("type"):
                    entry["type"] = meta["type"]
                if meta.get("status"):
                    entry["status"] = meta["status"]
                if meta.get("run_id"):
                    entry["run_id"] = meta["run_id"]

            if rel.startswith("Modules/"):
                groups["modules"].append(entry)
            elif rel.startswith("Prompts & Playbooks/"):
                groups["playbooks"].append(entry)
            elif rel.startswith("Reference Frameworks/"):
                groups["reference"].append(entry)
            elif rel.startswith("Templates/"):
                groups["templates"].append(entry)
            elif rel.startswith("Runs/"):
                groups["runs"].append(entry)
            elif rel.startswith("Canvases/") or p.suffix == ".canvas":
                groups["canvases"].append(entry)
            elif "/" not in rel:
                groups["core"].append(entry)
            else:
                groups["other"].append(entry)

        if cat != "all":
            if cat in groups:
                return {
                    "workflow_root": str(self.wf_root),
                    "category": cat,
                    "items": groups[cat],
                    "count": len(groups[cat]),
                }
            if cat == "vault":
                top_dirs = sorted(
                    d.name for d in self.vault.iterdir() if d.is_dir() and not d.name.startswith(".")
                )
                return {
                    "vault_root": str(self.vault),
                    "top_level_folders": top_dirs,
                }
            return {"error": f"Unknown category '{category}'. Use: all, core, modules, playbooks, reference, templates, runs, canvases, vault."}

        return {
            "vault_root": str(self.vault),
            "workflow_root": str(self.wf_root),
            "aliases": sorted(ALIASES.keys()),
            "groups": {k: v for k, v in groups.items() if v},
            "total_files": sum(len(v) for v in groups.values()),
        }

    def read_workflow(
        self,
        target: str,
        section: str | None = None,
        max_chars: int = 0,
    ) -> dict[str, Any]:
        path = self._resolve_target(target)
        raw = path.read_text(encoding="utf-8", errors="replace")
        meta, body = self.parse_frontmatter(raw) if path.suffix == ".md" else ({}, raw)

        content = raw
        if section and path.suffix == ".md":
            sec_low = section.lower().strip()
            lines = body.splitlines()
            start = None
            level = 0
            for idx, line in enumerate(lines):
                m = re.match(r"^(#{1,6})\s+(.*)$", line)
                if m:
                    h_level = len(m.group(1))
                    h_title = m.group(2).strip().lower()
                    if start is None:
                        if sec_low in h_title:
                            start = idx
                            level = h_level
                    else:
                        if h_level <= level:
                            content = "\n".join(lines[start:idx]).strip()
                            break
            else:
                if start is not None:
                    content = "\n".join(lines[start:]).strip()
                else:
                    return {
                        "path": path.relative_to(self.vault).as_posix(),
                        "error": f"Section matching '{section}' not found",
                        "available_headings": [
                            line.strip() for line in lines if re.match(r"^#{1,4}\s+", line)
                        ],
                    }

        truncated = False
        if max_chars and max_chars > 0 and len(content) > max_chars:
            content = content[:max_chars] + "\n...[truncated]"
            truncated = True

        return {
            "path": path.relative_to(self.vault).as_posix(),
            "frontmatter": meta,
            "content": content,
            "truncated": truncated,
            "chars": len(content),
        }

    def get_playbook(self, query: str | int) -> dict[str, Any]:
        pb_path = self._resolve_target("playbooks")
        raw = pb_path.read_text(encoding="utf-8", errors="replace")
        _, body = self.parse_frontmatter(raw)

        # Split strictly on "## Playbook N:" so nested "## Phase Snapshot" stays inside Playbook 4
        matches = list(re.finditer(r"^##\s+Playbook\s+(\d+):\s*(.+)$", body, flags=re.MULTILINE))
        playbooks: list[dict[str, Any]] = []
        for idx, m in enumerate(matches):
            num = int(m.group(1))
            title = m.group(2).strip()
            start = m.start()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
            block = body[start:end].strip()
            playbooks.append({"number": num, "title": title, "content": block})

        q_str = str(query).strip().lower()
        if q_str in ("all", "list", ""):
            return {
                "path": pb_path.relative_to(self.vault).as_posix(),
                "playbooks": [{"number": p["number"], "title": p["title"]} for p in playbooks],
            }

        # Match by number
        num_match = re.search(r"\b([1-9]\d*)\b", q_str)
        if num_match:
            wanted = int(num_match.group(1))
            for p in playbooks:
                if p["number"] == wanted:
                    return {
                        "path": pb_path.relative_to(self.vault).as_posix(),
                        **p,
                    }

        # Match by keyword
        for p in playbooks:
            if q_str in p["title"].lower() or q_str in p["content"].lower():
                return {
                    "path": pb_path.relative_to(self.vault).as_posix(),
                    **p,
                }

        return {
            "error": f"No playbook matching '{query}'",
            "available": [{"number": p["number"], "title": p["title"]} for p in playbooks],
        }

    def list_runs(
        self,
        profile: str | None = None,
        status: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        runs_dir = self.wf_root / "Runs"
        if not runs_dir.exists():
            return {"runs": [], "kpis": {}, "error": f"Runs directory not found: {runs_dir}"}

        runs: list[dict[str, Any]] = []
        for p in sorted(runs_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
            meta, _ = self.parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            if not meta.get("run_id") and not meta.get("profile"):
                continue
            if profile and str(meta.get("profile", "")).lower() != profile.lower():
                continue
            if status and str(meta.get("status", "")).lower() != status.lower():
                continue
            runs.append(
                {
                    "file": p.name,
                    "path": p.relative_to(self.vault).as_posix(),
                    "run_id": meta.get("run_id", ""),
                    "title": meta.get("title", p.stem),
                    "profile": meta.get("profile", ""),
                    "status": meta.get("status", ""),
                    "risk_tier": meta.get("risk_tier", ""),
                    "autonomy_level": meta.get("autonomy_level", ""),
                    "model_primary": meta.get("model_primary", ""),
                    "tokens_total": meta.get("tokens_total", 0),
                    "cache_hit_pct": meta.get("cache_hit_pct", 0),
                    "smart_zone_ok": meta.get("smart_zone_ok", True),
                    "cost_usd": meta.get("cost_usd", 0.0),
                    "retries": meta.get("retries", 0),
                    "escalated_to_cloud": meta.get("escalated_to_cloud", False),
                    "qa_verdict": meta.get("qa_verdict", ""),
                    "updated": str(meta.get("updated", "")),
                }
            )

        # Compute aggregate KPIs across matched runs
        total = len(runs)
        cloud_runs = [r for r in runs if r["profile"] == "full-cloud-agent"]
        local_runs = [r for r in runs if r["profile"] == "local-model-lean"]
        pass_runs = [r for r in runs if str(r["qa_verdict"]).upper() == "PASS"]
        sz_runs = [r for r in runs if r["smart_zone_ok"] is True]
        rolled_back = [r for r in runs if str(r["status"]).lower() == "rolled_back"]
        escalated = [r for r in runs if r["escalated_to_cloud"] is True]

        avg_cache = (
            round(sum(float(r["cache_hit_pct"] or 0) for r in cloud_runs) / len(cloud_runs), 1)
            if cloud_runs
            else 0.0
        )
        total_cost = round(sum(float(r["cost_usd"] or 0) for r in runs), 4)

        kpis = {
            "total_runs": total,
            "cloud_runs": len(cloud_runs),
            "local_runs": len(local_runs),
            "first_pass_qa_rate_pct": round(len(pass_runs) * 100.0 / total, 1) if total else 0.0,
            "cloud_avg_cache_hit_pct": avg_cache,
            "local_offload_ratio_pct": round(len(local_runs) * 100.0 / total, 1) if total else 0.0,
            "smart_zone_compliance_pct": round(len(sz_runs) * 100.0 / total, 1) if total else 0.0,
            "rollback_rate_pct": round(len(rolled_back) * 100.0 / total, 1) if total else 0.0,
            "escalated_count": len(escalated),
            "total_cost_usd": total_cost,
        }

        return {
            "runs_dir": runs_dir.relative_to(self.vault).as_posix(),
            "kpis": kpis,
            "runs": runs[: max(1, limit)],
        }

    def _next_run_id(self, profile: str, today: dt.date) -> str:
        prefix = "LOCAL" if "local" in profile.lower() else "RUN"
        date_tag = today.strftime("%Y-%m%d")
        runs_dir = self.wf_root / "Runs"
        max_seq = 0
        pattern = re.compile(rf"^{prefix}-{re.escape(date_tag)}-(\d+)$")
        if runs_dir.exists():
            for p in runs_dir.glob("*.md"):
                meta, _ = self.parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
                rid = str(meta.get("run_id", ""))
                m = pattern.match(rid)
                if m:
                    max_seq = max(max_seq, int(m.group(1)))
        return f"{prefix}-{date_tag}-{max_seq + 1:03d}"

    def create_run(
        self,
        title: str,
        profile: str = "full-cloud-agent",
        goal: str = "",
        risk_tier: str | None = None,
        autonomy_level: str | None = None,
        model_primary: str | None = None,
        target_files: list[str] | None = None,
        done_command: str = "",
        git_checkpoint: str = "",
        budget_cap_usd: float | None = None,
    ) -> dict[str, Any]:
        is_local = "local" in profile.lower()
        norm_profile = "local-model-lean" if is_local else "full-cloud-agent"
        tpl_path = self._resolve_target("local-template" if is_local else "cloud-template")
        raw = tpl_path.read_text(encoding="utf-8")
        meta, body = self.parse_frontmatter(raw)

        today = dt.date.today()
        run_id = self._next_run_id(norm_profile, today)

        meta["run_id"] = run_id
        meta["title"] = title
        meta["profile"] = norm_profile
        meta["status"] = "running"
        if risk_tier:
            meta["risk_tier"] = risk_tier
        if autonomy_level:
            meta["autonomy_level"] = autonomy_level
        if model_primary:
            meta["model_primary"] = model_primary
        if git_checkpoint:
            meta["git_checkpoint"] = git_checkpoint
        if budget_cap_usd is not None and not is_local:
            meta["budget_cap_usd"] = budget_cap_usd
        meta["updated"] = today.isoformat()

        body = body.replace("{{title}}", title)
        if is_local:
            if goal:
                body = body.replace("<goal></goal>", f"<goal>{goal}</goal>")
            if target_files:
                files_block = "\n".join(f"    - {f}" for f in target_files)
                body = body.replace("<target_files>\n    - \n  </target_files>", f"<target_files>\n{files_block}\n  </target_files>")
            if done_command:
                body = body.replace("<done_command></done_command>", f"<done_command>{done_command}</done_command>")
            if git_checkpoint:
                body = body.replace("**Git Rollback Checkpoint SHA**: ``", f"**Git Rollback Checkpoint SHA**: `{git_checkpoint}`")
        else:
            if goal:
                body = body.replace("- **Mục tiêu chính**:", f"- **Mục tiêu chính**: {goal}")
            if git_checkpoint:
                body = body.replace("**Git Rollback Checkpoint SHA**: ``", f"**Git Rollback Checkpoint SHA**: `{git_checkpoint}`")

        runs_dir = self.wf_root / "Runs"
        runs_dir.mkdir(parents=True, exist_ok=True)
        slug = self._slugify(title)
        out_path = self._ensure_within_vault(runs_dir / f"{run_id} - {slug}.md")
        out_path.write_text(self.dump_frontmatter(meta) + "\n" + body.lstrip("\n"), encoding="utf-8")

        return {
            "created": True,
            "run_id": run_id,
            "profile": norm_profile,
            "path": out_path.relative_to(self.vault).as_posix(),
            "abs_path": str(out_path),
            "wikilink": f"[[{out_path.stem}]]",
        }

    def _find_run_file(self, run_id_or_file: str) -> Path:
        runs_dir = self.wf_root / "Runs"
        if not runs_dir.exists():
            raise FileNotFoundError(f"Runs directory not found: {runs_dir}")
        needle = run_id_or_file.strip().lower()
        for p in sorted(runs_dir.glob("*.md")):
            if needle in (p.name.lower(), p.stem.lower()):
                return self._ensure_within_vault(p)
            meta, _ = self.parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            if str(meta.get("run_id", "")).lower() == needle:
                return self._ensure_within_vault(p)
        # Fallback partial match
        for p in sorted(runs_dir.glob("*.md")):
            if needle in p.stem.lower():
                return self._ensure_within_vault(p)
        raise FileNotFoundError(f"Run note not found: {run_id_or_file}")

    def update_run(
        self,
        run_id_or_file: str,
        updates: dict[str, Any] | None = None,
        append_markdown: str | None = None,
    ) -> dict[str, Any]:
        path = self._find_run_file(run_id_or_file)
        raw = path.read_text(encoding="utf-8")
        meta, body = self.parse_frontmatter(raw)

        changed_keys: list[str] = []
        if updates:
            for k, v in updates.items():
                meta[k] = v
                changed_keys.append(k)

            # Auto-derive tokens_total and cache_hit_pct when component counts are supplied
            if ("tokens_input" in updates or "tokens_output" in updates) and "tokens_total" not in updates:
                tin = int(meta.get("tokens_input") or 0)
                tout = int(meta.get("tokens_output") or 0)
                if tin or tout:
                    meta["tokens_total"] = tin + tout
                    changed_keys.append("tokens_total")
            if ("tokens_input" in updates or "tokens_cached" in updates) and "cache_hit_pct" not in updates:
                tin = int(meta.get("tokens_input") or 0)
                tcached = int(meta.get("tokens_cached") or 0)
                if tin > 0:
                    meta["cache_hit_pct"] = round(tcached * 100.0 / tin, 1)
                    changed_keys.append("cache_hit_pct")

        meta["updated"] = dt.date.today().isoformat()

        new_body = body
        if append_markdown:
            new_body = new_body.rstrip() + "\n\n" + append_markdown.strip() + "\n"

        path.write_text(self.dump_frontmatter(meta) + "\n" + new_body.lstrip("\n"), encoding="utf-8")
        return {
            "updated": True,
            "run_id": meta.get("run_id", ""),
            "path": path.relative_to(self.vault).as_posix(),
            "changed_keys": sorted(set(changed_keys)),
            "appended": bool(append_markdown),
            "frontmatter": meta,
        }

    def create_spec(
        self,
        title: str,
        objective: str = "",
        risk_tier: str = "L2",
        constraints: list[str] | None = None,
        non_goals: list[str] | None = None,
    ) -> dict[str, Any]:
        tpl_path = self._resolve_target("spec-template")
        raw = tpl_path.read_text(encoding="utf-8")
        meta, body = self.parse_frontmatter(raw)

        today = dt.date.today()
        meta["title"] = title
        meta["status"] = "draft"
        meta["risk_tier"] = risk_tier
        meta["updated"] = today.isoformat()

        body = body.replace("{{title}}", title)
        if objective:
            body = re.sub(r"(## 1\. Spec .*?\n)", rf"\1\n**Objective**: {objective}\n", body, count=1)
        if constraints:
            c_block = "\n".join(f"- {c}" for c in constraints)
            body += f"\n\n### Constraints\n{c_block}\n"
        if non_goals:
            ng_block = "\n".join(f"- {ng}" for ng in non_goals)
            body += f"\n\n### Non-Goals\n{ng_block}\n"

        specs_dir = self.wf_root / "Specs"
        specs_dir.mkdir(parents=True, exist_ok=True)
        slug = self._slugify(title)
        out_path = self._ensure_within_vault(specs_dir / f"SPEC-{today.strftime('%Y-%m%d')} - {slug}.md")
        out_path.write_text(self.dump_frontmatter(meta) + "\n" + body.lstrip("\n"), encoding="utf-8")

        return {
            "created": True,
            "path": out_path.relative_to(self.vault).as_posix(),
            "abs_path": str(out_path),
            "wikilink": f"[[{out_path.stem}]]",
        }

    def read_canvas(self, canvas_name: str) -> dict[str, Any]:
        low = canvas_name.strip().lower()
        if low in CANVAS_ALIASES:
            path = self._ensure_within_vault(self.wf_root / CANVAS_ALIASES[low])
        else:
            path = self._resolve_target(canvas_name)
        data = json.loads(path.read_text(encoding="utf-8"))
        nodes = data.get("nodes", [])
        edges = data.get("edges", [])

        node_map: dict[str, str] = {}
        parsed_nodes: list[dict[str, Any]] = []
        for n in nodes:
            nid = n.get("id", "")
            ntype = n.get("type", "text")
            label = n.get("label") or n.get("file") or n.get("text", "")
            first_line = str(label).strip().splitlines()[0] if str(label).strip() else nid
            node_map[nid] = first_line[:90]
            parsed_nodes.append(
                {
                    "id": nid,
                    "type": ntype,
                    "summary": first_line[:120],
                    "text": n.get("text", "")[:400] if ntype == "text" else "",
                    "file": n.get("file", "") if ntype == "file" else "",
                }
            )

        parsed_edges: list[dict[str, str]] = []
        for e in edges:
            fn = e.get("fromNode", "")
            tn = e.get("toNode", "")
            parsed_edges.append(
                {
                    "from": node_map.get(fn, fn),
                    "to": node_map.get(tn, tn),
                    "label": e.get("label", ""),
                }
            )

        return {
            "path": path.relative_to(self.vault).as_posix(),
            "node_count": len(parsed_nodes),
            "edge_count": len(parsed_edges),
            "nodes": parsed_nodes,
            "edges": parsed_edges,
        }

    def search_vault(
        self,
        query: str,
        scope: str = "workflows",
        max_hits: int = 20,
    ) -> dict[str, Any]:
        search_root = self.vault if scope.lower() == "vault" else self.wf_root
        if not search_root.exists():
            return {"error": f"Search root not found: {search_root}", "hits": []}

        q = query.strip()
        if not q:
            return {"error": "Query cannot be empty", "hits": []}

        pat = re.compile(re.escape(q), flags=re.IGNORECASE)
        hits: list[dict[str, Any]] = []
        for p in sorted(search_root.rglob("*.md")):
            if any(part.startswith(".") for part in p.relative_to(self.vault).parts):
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            for idx, line in enumerate(text.splitlines(), 1):
                if pat.search(line):
                    hits.append(
                        {
                            "file": p.relative_to(self.vault).as_posix(),
                            "line": idx,
                            "snippet": line.strip()[:180],
                        }
                    )
                    if len(hits) >= max_hits:
                        return {
                            "query": q,
                            "scope": scope,
                            "truncated": True,
                            "hits": hits,
                        }

        return {
            "query": q,
            "scope": scope,
            "truncated": False,
            "hits": hits,
        }

    def append_compound_lesson(
        self,
        lesson: str,
        category: str = "rule",
        run_id: str | None = None,
    ) -> dict[str, Any]:
        today = dt.date.today().isoformat()
        lessons_path = self._ensure_within_vault(self.wf_root / "Compound Lessons.md")
        if not lessons_path.exists():
            header = (
                "---\n"
                "title: Compound Lessons\n"
                "type: knowledge-base\n"
                "tags:\n"
                "  - agentic-workflow\n"
                "  - compound-engineering\n"
                f"updated: {today}\n"
                "---\n\n"
                "# Compound Lessons\n\n"
                "Ghi chú các bẫy kỹ thuật, quy ước ẩn và bài học rút ra sau mỗi run. Về Hub: [[00 - Agentic Workflow Hub]].\n\n"
            )
            lessons_path.write_text(header, encoding="utf-8")

        raw = lessons_path.read_text(encoding="utf-8")
        meta, body = self.parse_frontmatter(raw)
        meta["updated"] = today

        ref = f" (from `{run_id}`)" if run_id else ""
        entry = f"- [{today}] `{category}`{ref}: {lesson.strip()}\n"
        new_body = body.rstrip() + "\n" + entry
        lessons_path.write_text(self.dump_frontmatter(meta) + "\n" + new_body.lstrip("\n"), encoding="utf-8")

        run_updated = False
        if run_id:
            try:
                self.update_run(run_id, append_markdown=f"### Compound Lesson Logged\n{entry.strip()}")
                run_updated = True
            except FileNotFoundError:
                run_updated = False

        return {
            "logged": True,
            "path": lessons_path.relative_to(self.vault).as_posix(),
            "run_linked": run_updated,
            "entry": entry.strip(),
        }

    def validate_workflows(self) -> dict[str, Any]:
        if not self.wf_root.exists():
            return {"ok": False, "error": f"Workflow folder not found: {self.wf_root}"}

        valid_stems = {
            f.stem
            for f in self.wf_root.rglob("*")
            if f.is_file() and f.suffix in (".md", ".canvas", ".base")
        }
        md_files = sorted(self.wf_root.rglob("*.md"))
        broken_links: list[dict[str, str]] = []
        yaml_errors: list[str] = []
        canvas_status: list[dict[str, Any]] = []
        base_status: list[dict[str, Any]] = []

        for f in md_files:
            text = f.read_text(encoding="utf-8", errors="replace")
            if not text.startswith("---\n") or "\n---\n" not in text[4:]:
                yaml_errors.append(f.relative_to(self.wf_root).as_posix())
            for m in re.finditer(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]", text):
                target = m.group(1).strip()
                t = re.sub(r"\.(base|canvas)$", "", target)
                if target not in valid_stems and t not in valid_stems and "<" not in target and "Tên" not in target:
                    broken_links.append(
                        {"file": f.relative_to(self.wf_root).as_posix(), "target": target}
                    )

        for c in sorted(self.wf_root.rglob("*.canvas")):
            try:
                d = json.loads(c.read_text(encoding="utf-8"))
                canvas_status.append(
                    {"file": c.name, "ok": True, "nodes": len(d.get("nodes", [])), "edges": len(d.get("edges", []))}
                )
            except Exception as exc:
                canvas_status.append({"file": c.name, "ok": False, "error": str(exc)})

        for b in sorted(self.wf_root.rglob("*.base")):
            lines = b.read_text(encoding="utf-8", errors="replace").splitlines()
            base_status.append({"file": b.name, "ok": len(lines) > 0, "lines": len(lines)})

        all_ok = (
            not yaml_errors
            and not broken_links
            and all(c["ok"] for c in canvas_status)
            and all(b["ok"] for b in base_status)
        )
        return {
            "ok": all_ok,
            "markdown_files": len(md_files),
            "yaml_errors": yaml_errors,
            "broken_links": broken_links,
            "canvases": canvas_status,
            "bases": base_status,
        }
