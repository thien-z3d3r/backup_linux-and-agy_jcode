#!/usr/bin/env python3
"""Empirical quota & static context-load auditor for agy."""

import argparse
import glob
import hashlib
import json
import os
from pathlib import Path
from typing import Any


def _estimate_tokens(byte_count: int) -> int:
    return max(1, byte_count // 4) if byte_count else 0


def audit_transcript(path: Path) -> dict[str, Any]:
    uncached_in = 0
    cache_read = 0
    out_tokens = 0
    steps = 0
    models: dict[str, int] = {}
    tools: dict[str, int] = {}
    spikes: list[dict[str, Any]] = []
    pending_tools: list[str] = []

    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            if "input_tokens" in entry or "cache_read_tokens" in entry:
                steps += 1
                step_in = int(entry.get("input_tokens") or 0)
                step_cache = int(entry.get("cache_read_tokens") or 0)
                step_out = int(entry.get("output_tokens") or 0)
                uncached_in += step_in
                cache_read += step_cache
                out_tokens += step_out
                model = entry.get("model") or "unknown"
                models[model] = models.get(model, 0) + 1

                if steps > 1 and step_in >= 8000:
                    spikes.append({
                        "step": entry.get("step_index"),
                        "uncached_in": step_in,
                        "after_tools": pending_tools[:],
                    })
                pending_tools = []

            call_names = [tc.get("name", "?") for tc in (entry.get("tool_calls") or [])]
            for name in call_names:
                tools[name] = tools.get(name, 0) + 1
            if call_names:
                pending_tools = call_names

    total_in = uncached_in + cache_read
    cache_hit_pct = round((cache_read / total_in * 100.0), 1) if total_in else 0.0
    sid = path.parts[-4] if len(path.parts) >= 4 else path.name

    return {
        "session_id": sid[:12],
        "path": str(path),
        "steps": steps,
        "uncached_input_tokens": uncached_in,
        "cache_read_tokens": cache_read,
        "total_input_tokens": total_in,
        "output_tokens": out_tokens,
        "cache_hit_pct": cache_hit_pct,
        "models": models,
        "top_tools": sorted(tools.items(), key=lambda kv: -kv[1])[:5],
        "spikes": sorted(spikes, key=lambda s: -s["uncached_in"])[:5],
    }


def find_transcripts(roots: list[Path], limit: int) -> list[Path]:
    matches: list[str] = []
    for root in roots:
        pattern = str(root / "*" / ".system_generated" / "logs" / "transcript.jsonl")
        matches.extend(glob.glob(pattern))
    matches.sort(key=os.path.getmtime, reverse=True)
    return [Path(m) for m in matches[:limit]]


def audit_static_context(home: Path, cwd: Path) -> dict[str, Any]:
    rule_files: list[Path] = []
    for candidate in (cwd / "AGENTS.md", cwd / "GEMINI.md", home / "AGENTS.md", home / "GEMINI.md"):
        if candidate.is_file() and candidate not in rule_files:
            rule_files.append(candidate)

    plugin_rules = sorted(glob.glob(str(home / ".gemini" / "config" / "plugins" / "*" / "rules" / "*.md")))
    for p in plugin_rules:
        path = Path(p)
        if path not in rule_files:
            rule_files.append(path)

    rules_report = []
    hashes: dict[str, list[str]] = {}
    total_rule_bytes = 0
    for rf in rule_files:
        data = rf.read_bytes()
        size = len(data)
        total_rule_bytes += size
        digest = hashlib.sha256(data).hexdigest()[:12]
        hashes.setdefault(digest, []).append(str(rf))
        rules_report.append({
            "path": str(rf),
            "bytes": size,
            "est_tokens": _estimate_tokens(size),
            "sha256_12": digest,
        })

    # Detect near-duplicate AGENTS.md vs GEMINI.md by normalized line overlap
    near_dupes: list[dict[str, Any]] = []
    for base_dir in {cwd, home}:
        a, g = base_dir / "AGENTS.md", base_dir / "GEMINI.md"
        if a.is_file() and g.is_file():
            la = {ln.strip() for ln in a.read_text(errors="replace").splitlines() if ln.strip()}
            lg = {ln.strip() for ln in g.read_text(errors="replace").splitlines() if ln.strip()}
            if la and lg:
                overlap = len(la & lg) / max(len(la), len(lg))
                if overlap >= 0.7:
                    near_dupes.append({
                        "files": [str(a), str(g)],
                        "line_overlap_pct": round(overlap * 100.0, 1),
                        "wasted_bytes_est": min(a.stat().st_size, g.stat().st_size),
                    })

    plugins_dir = home / ".gemini" / "config" / "plugins"
    plugin_count = len([p for p in plugins_dir.iterdir() if p.is_dir()]) if plugins_dir.is_dir() else 0

    catalog_path = home / ".gemini" / "config" / "skills_catalog.json"
    indexed_skills = 0
    if catalog_path.is_file():
        try:
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            indexed_skills = int(catalog.get("count") or len(catalog.get("skills") or []))
        except (OSError, json.JSONDecodeError):
            indexed_skills = 0

    return {
        "rules": rules_report,
        "total_rule_bytes": total_rule_bytes,
        "total_rule_est_tokens": _estimate_tokens(total_rule_bytes),
        "exact_duplicates": [paths for paths in hashes.values() if len(paths) > 1],
        "near_duplicates": near_dupes,
        "plugin_count": plugin_count,
        "indexed_skills": indexed_skills,
    }


def _print_human(sessions: list[dict[str, Any]], static: dict[str, Any]) -> None:
    print("=== Static Always-On Context Load ===")
    print(
        f"Rules: {len(static['rules'])} files, {static['total_rule_bytes']} bytes "
        f"(~{static['total_rule_est_tokens']} tokens/turn)"
    )
    for r in static["rules"]:
        print(f"  - {r['bytes']:5d} B (~{r['est_tokens']:4d} tok)  {r['path']}")
    for dup in static["near_duplicates"]:
        print(
            f"  [!] Near-duplicate rules ({dup['line_overlap_pct']}% overlap, "
            f"~{dup['wasted_bytes_est']} B wasted/turn): {' <-> '.join(dup['files'])}"
        )
    print(f"Plugins dir count: {static['plugin_count']} | Indexed skills: {static['indexed_skills']}")

    print("\n=== Recent Session Telemetry ===")
    if not sessions:
        print("No transcript.jsonl files found.")
        return
    for s in sessions:
        models_str = ", ".join(f"{k}({v})" for k, v in s["models"].items())
        print(
            f"- {s['session_id']}  steps={s['steps']:3d}  "
            f"uncached_in={s['uncached_input_tokens']:7d}  "
            f"cache_read={s['cache_read_tokens']:8d} ({s['cache_hit_pct']:4.1f}%)  "
            f"out={s['output_tokens']:6d}  models=[{models_str}]"
        )
        if s["spikes"]:
            top = ", ".join(f"step {sp['step']}:+{sp['uncached_in']}({','.join(sp['after_tools'])})" for sp in s["spikes"][:3])
            print(f"    spikes: {top}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit agy session token burn and static context load.")
    parser.add_argument("--sessions", type=int, default=10, help="Max recent transcripts to inspect")
    parser.add_argument("--static-only", action="store_true", help="Only audit static context files")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument("--home", type=Path, default=Path.home(), help="Override home directory")
    parser.add_argument("--cwd", type=Path, default=Path.cwd(), help="Override working directory")
    args = parser.parse_args()

    static = audit_static_context(args.home, args.cwd)
    sessions: list[dict[str, Any]] = []
    if not args.static_only:
        roots = [
            args.home / ".gemini" / "antigravity-cli" / "brain",
            args.home / ".gemini" / "antigravity" / "brain",
        ]
        sessions = [audit_transcript(p) for p in find_transcripts(roots, args.sessions)]

    if args.json:
        print(json.dumps({"static": static, "sessions": sessions}, indent=2))
    else:
        _print_human(sessions, static)


if __name__ == "__main__":
    main()
