#!/usr/bin/env python3
"""
jcode-kit: Unified local-model-friendly indexer, BM25 router, and loader for
Jcode skills, plugin commands, agent personas, and plugins.

Designed so small/local models (e.g. 7B-27B via llama.cpp TurboQuant / Ollama)
stay well under compact context budgets while retaining full on-demand access
to 1,100+ skills, 340+ commands, 420+ agents, and 48+ plugins.
"""

import argparse
import json
import math
import os
import re
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HOME = Path.home()
JCODE_HOME = Path(os.environ.get("JCODE_HOME", HOME / ".jcode"))
INDEX_DIR = JCODE_HOME / "catalog"
INDEX_FILE = INDEX_DIR / "library_index.json"

SKILL_DIRS = [
    HOME / "jcode_cfg" / "skills",
    HOME / ".agents" / "skills-vault",
]

PLUGIN_DIRS = [
    HOME / ".gemini" / "config" / "plugins",
    HOME / ".claude" / "plugins" / "marketplaces",
    HOME / ".agents" / "plugins",
]

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "he", "in", "is", "it", "its", "of", "on", "that", "the", "to", "was",
    "were", "will", "with", "use", "when", "user", "asks", "should", "this",
    "you", "your", "can", "into", "or", "all", "any", "using", "about", "how",
    "reply", "exactly", "print", "output", "return", "tell", "explain", "just",
    "short", "brief", "please", "help", "hello", "hi", "ok", "yes", "no",
}

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    tokens = TOKEN_RE.findall(text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def parse_frontmatter(text: str) -> tuple[dict, str]:
    meta: dict[str, str] = {}
    body = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            front = parts[1]
            body = parts[2].lstrip("\r\n")
            i = 0
            lines = front.splitlines()
            while i < len(lines):
                m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", lines[i])
                if m:
                    k = m.group(1).strip().lower()
                    v = m.group(2).strip()
                    # YAML block scalar (>- or |): gather indented continuation lines
                    if v in (">", "|-", "|", ">-"):
                        chunks = []
                        i += 1
                        while i < len(lines) and (lines[i].startswith("  ") or lines[i].strip() == ""):
                            chunks.append(lines[i].strip())
                            i += 1
                        meta[k] = " ".join(c for c in chunks if c).strip() or v
                        continue
                    else:
                        meta[k] = v.strip("\"'")
                i += 1
    return meta, body


def extract_description(meta: dict, body: str) -> str:
    d = meta.get("description", "")
    if d and d not in (">", "|", "|-"):
        return d[:260]
    for line in body.splitlines():
        s = line.strip()
        if s and not s.startswith("#") and not s.startswith("```") and len(s) > 12:
            return s[:260]
    return ""


def compact_markdown(text: str, max_chars: int) -> str:
    """Strip bloated examples/HTML/boilerplate while preserving actionable guidance."""
    _, body = parse_frontmatter(text)
    # Remove <example>...</example> blocks often present in agent personas
    body = re.sub(r"<example>.*?</example>", "", body, flags=re.DOTALL | re.IGNORECASE)
    # Collapse excessive blank lines
    lines = []
    blank = 0
    for line in body.splitlines():
        if not line.strip():
            blank += 1
            if blank <= 1:
                lines.append("")
        else:
            blank = 0
            lines.append(line.rstrip())
    cleaned = "\n".join(lines).strip()
    if max_chars > 0 and len(cleaned) > max_chars:
        cleaned = cleaned[: max_chars - 32].rsplit("\n", 1)[0] + "\n\n[truncated for local context]"
    return cleaned


def build_index() -> dict:
    t0 = time.time()
    items: list[dict] = []
    seen_keys: set[tuple[str, str]] = set()

    # 1. Index Skills
    #    Top-level dirs: if SKILL.md -> skill entry; else if nested skills/ with
    #    SKILL.md files -> collection entry plus one indexed item per nested skill
    #    so the router can find them (keyed `<collection>/<rel>`).
    _COLLECTIONS = {"anthropics-skills", "emilkowalski-skills", "mattpocock-skills", "superpowers"}

    def _fm_desc(path: Path) -> str:
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")[:4096]
        except OSError:
            return ""
        if raw.startswith("---"):
            parts = raw.split("---", 2)
            if len(parts) >= 3:
                m = re.search(r"^description\s*:\s*(.+)$", parts[1], re.M)
                if m:
                    d = m.group(1).strip().strip("\"'")
                    if d and d not in (">", "|", "|-"):
                        return d[:260]
        for line in raw.splitlines():
            s = line.strip()
            if s and not s.startswith("#") and not s.startswith("```") and len(s) > 12:
                return s[:260]
        return ""

    for sdir in SKILL_DIRS:
        if not sdir.is_dir():
            continue
        for entry in sorted(sdir.iterdir()):
            skill_md = entry / "SKILL.md"
            if skill_md.is_file():
                name = entry.name
                key = ("skill", name.lower())
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                try:
                    raw = skill_md.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                meta, body = parse_frontmatter(raw[:8192])
                desc = extract_description(meta, body)
                display_name = meta.get("name", name)
                items.append({
                    "id": f"skill:{name}",
                    "name": name,
                    "display_name": display_name,
                    "kind": "skill",
                    "plugin": "vault",
                    "description": desc,
                    "path": str(skill_md.resolve()),
                    "bytes": skill_md.stat().st_size,
                })
            else:
                # Collection: top-level dir without its own SKILL.md
                if entry.name not in _COLLECTIONS:
                    continue
                key = ("skill", entry.name.lower())
                if key not in seen_keys:
                    seen_keys.add(key)
                    cdir = entry / "skills"
                    n = sum(1 for _ in cdir.rglob("SKILL.md")) if cdir.is_dir() else 0
                    items.append({
                        "id": f"skill:{entry.name}",
                        "name": entry.name,
                        "display_name": entry.name,
                        "kind": "skill",
                        "plugin": "vault",
                        "description": f"Skill collection '{entry.name}' with {n} nested skills. Search or pin as {entry.name}/<skill>.",
                        "path": str(entry),
                        "bytes": 0,
                    })
                # Nested skills under collection/skills/**
                cdir = entry / "skills"
                if not cdir.is_dir():
                    continue
                for nm in sorted(cdir.rglob("SKILL.md")):
                    if not nm.is_file():
                        continue
                    rel = nm.parent.relative_to(cdir).as_posix()
                    full = f"{entry.name}/{rel}"
                    nkey = ("skill", full.lower())
                    if nkey in seen_keys:
                        continue
                    seen_keys.add(nkey)
                    items.append({
                        "id": f"skill:{full}",
                        "name": full,
                        "display_name": rel,
                        "kind": "skill",
                        "plugin": "vault",
                        "description": _fm_desc(nm),
                        "path": str(nm),
                        "bytes": nm.stat().st_size,
                    })

    # 2. Index Plugins, Commands, and Agent Personas
    for pbase in PLUGIN_DIRS:
        if not pbase.is_dir():
            continue
        for pdir in sorted(pbase.iterdir()):
            if not pdir.is_dir():
                continue
            # Support marketplace nesting (e.g. claude-plugins-official/plugins/<name>)
            plugin_roots = [pdir]
            nested_plugins = pdir / "plugins"
            if nested_plugins.is_dir():
                plugin_roots.extend([d for d in sorted(nested_plugins.iterdir()) if d.is_dir()])

            for root in plugin_roots:
                pname = root.name
                # Plugin entry itself
                pjson = root / "plugin.json"
                if not pjson.is_file():
                    pjson = root / ".claude-plugin" / "plugin.json"
                readme = root / "README.md"
                pdesc = ""
                if pjson.is_file():
                    try:
                        pdata = json.loads(pjson.read_text(encoding="utf-8", errors="replace"))
                        pdesc = str(pdata.get("description", ""))[:260]
                    except Exception:
                        pass
                if not pdesc and readme.is_file():
                    try:
                        _, rbody = parse_frontmatter(readme.read_text(encoding="utf-8", errors="replace")[:4096])
                        pdesc = extract_description({}, rbody)
                    except OSError:
                        pass

                pkey = ("plugin", pname.lower())
                if (pjson.is_file() or (root / "commands").is_dir() or (root / "agents").is_dir()) and pkey not in seen_keys:
                    seen_keys.add(pkey)
                    target_doc = pjson if pjson.is_file() else (readme if readme.is_file() else root)
                    items.append({
                        "id": f"plugin:{pname}",
                        "name": pname,
                        "display_name": pname,
                        "kind": "plugin",
                        "plugin": pname,
                        "description": pdesc or f"Plugin bundle {pname}",
                        "path": str(target_doc),
                        "bytes": target_doc.stat().st_size if target_doc.is_file() else 0,
                    })

                # Commands inside plugin
                cmd_dir = root / "commands"
                if cmd_dir.is_dir():
                    for md in sorted(cmd_dir.rglob("*.md")):
                        cname = md.stem
                        ckey = ("command", f"{pname}:{cname}".lower())
                        if ckey in seen_keys:
                            continue
                        seen_keys.add(ckey)
                        try:
                            raw = md.read_text(encoding="utf-8", errors="replace")
                        except OSError:
                            continue
                        meta, body = parse_frontmatter(raw[:8192])
                        desc = extract_description(meta, body)
                        items.append({
                            "id": f"command:{pname}/{cname}",
                            "name": cname,
                            "display_name": f"/{cname}",
                            "kind": "command",
                            "plugin": pname,
                            "description": desc,
                            "path": str(md),
                            "bytes": md.stat().st_size,
                        })

                # Agents inside plugin
                ag_dir = root / "agents"
                if ag_dir.is_dir():
                    for md in sorted(ag_dir.rglob("*.md")):
                        aname = md.stem
                        akey = ("agent", f"{pname}:{aname}".lower())
                        if akey in seen_keys:
                            continue
                        seen_keys.add(akey)
                        try:
                            raw = md.read_text(encoding="utf-8", errors="replace")
                        except OSError:
                            continue
                        meta, body = parse_frontmatter(raw[:8192])
                        desc = extract_description(meta, body)
                        items.append({
                            "id": f"agent:{pname}/{aname}",
                            "name": aname,
                            "display_name": meta.get("name", aname),
                            "kind": "agent",
                            "plugin": pname,
                            "description": desc,
                            "path": str(md),
                            "bytes": md.stat().st_size,
                        })

    # Precompute BM25 metadata
    df: Counter[str] = Counter()
    total_len = 0
    for it in items:
        toks = tokenize(f"{it['name'].replace('-', ' ')} {it['display_name']} {it['plugin']} {it['description']}")
        # Boost name tokens lightly in stored tf
        tf = Counter(toks)
        for nt in tokenize(it["name"].replace("-", " ")):
            tf[nt] += 2
        it["_tf"] = dict(tf)
        it["_len"] = sum(tf.values()) or 1
        total_len += it["_len"]
        for t in tf.keys():
            df[t] += 1

    avgdl = (total_len / len(items)) if items else 1.0
    counts = Counter(it["kind"] for it in items)

    index_data = {
        "version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "build_ms": round((time.time() - t0) * 1000, 1),
        "counts": dict(counts),
        "total_items": len(items),
        "avgdl": avgdl,
        "df": dict(df),
        "items": items,
    }
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(json.dumps(index_data), encoding="utf-8")
    return index_data


def load_index() -> dict:
    if not INDEX_FILE.is_file():
        return build_index()
    return json.loads(INDEX_FILE.read_text(encoding="utf-8"))


def bm25_search(index: dict, query: str, kind: str = "all", limit: int = 5) -> list[tuple[float, dict]]:
    q_tokens = tokenize(query)
    q_lower = query.strip().lower().lstrip("/")
    items = index["items"]
    n_docs = max(len(items), 1)
    avgdl = index.get("avgdl", 10.0)
    df = index.get("df", {})
    k1 = 1.4
    b = 0.75

    scored: list[tuple[float, dict]] = []
    for it in items:
        if kind != "all" and it["kind"] != kind:
            continue
        score = 0.0
        name_l = it["name"].lower()
        # Exact & prefix bonuses
        if name_l == q_lower:
            score += 40.0
        elif q_lower and q_lower in name_l:
            score += 12.0

        tf_map = it.get("_tf", {})
        dl = it.get("_len", 1)
        for qt in q_tokens:
            f = tf_map.get(qt, 0)
            if f <= 0:
                continue
            doc_freq = df.get(qt, 0)
            idf = math.log(1.0 + (n_docs - doc_freq + 0.5) / (doc_freq + 0.5))
            denom = f + k1 * (1.0 - b + b * (dl / avgdl))
            score += idf * ((f * (k1 + 1.0)) / denom)

        if score > 0:
            # Slight tie-break preference: skill > command > agent > plugin
            kind_bonus = {"skill": 0.4, "command": 0.3, "agent": 0.2, "plugin": 0.1}.get(it["kind"], 0.0)
            scored.append((score + kind_bonus, it))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:limit]


def resolve_item(index: dict, name: str, kind: str = "all") -> dict | None:
    target = name.strip().lower().lstrip("/")
    exact = []
    for it in index["items"]:
        if kind != "all" and it["kind"] != kind:
            continue
        if it["name"].lower() == target or it["id"].lower() == target:
            exact.append(it)
    if exact:
        exact.sort(key=lambda x: {"skill": 0, "command": 1, "agent": 2, "plugin": 3}.get(x["kind"], 9))
        return exact[0]
    hits = bm25_search(index, name, kind=kind, limit=1)
    return hits[0][1] if hits else None


def cmd_index(args):
    idx = build_index()
    print(f"Indexed {idx['total_items']} items in {idx['build_ms']} ms -> {INDEX_FILE}")
    for k, v in sorted(idx["counts"].items()):
        print(f"  {k:10s}: {v}")


def cmd_search(args):
    idx = load_index()
    hits = bm25_search(idx, args.query, kind=args.type, limit=args.limit)
    if args.json:
        out = [
            {
                "score": round(s, 3),
                "id": it["id"],
                "name": it["name"],
                "kind": it["kind"],
                "plugin": it["plugin"],
                "description": it["description"],
                "path": it["path"],
                "est_tokens": max(1, it["bytes"] // 4),
            }
            for s, it in hits
        ]
        print(json.dumps(out, indent=2))
        return
    if not hits:
        print(f"No matches for '{args.query}' (type={args.type}).")
        return
    for s, it in hits:
        toks = max(1, it["bytes"] // 4)
        print(f"[{it['kind']:7s}] {it['name']} (plugin={it['plugin']}, score={s:.1f}, ~{toks} tok)")
        if it["description"]:
            print(f"          {it['description']}")


def cmd_show(args):
    idx = load_index()
    it = resolve_item(idx, args.name, kind=args.type)
    if not it:
        print(f"Not found: {args.name}", file=sys.stderr)
        sys.exit(1)
    p = Path(it["path"])
    if p.is_dir():
        print(f"# Plugin: {it['name']}\nPath: {p}\nContents: {', '.join(x.name for x in sorted(p.iterdir())[:25])}")
        return
    raw = p.read_text(encoding="utf-8", errors="replace")
    content = raw if args.raw else compact_markdown(raw, args.max_chars)
    print(f"# {it['kind'].upper()}: {it['name']} (from {it['plugin']})\n# Path: {p}\n\n{content}")


def cmd_pin(args):
    idx = load_index()
    target_root = (JCODE_HOME / "skills") if args.global_scope else (Path(args.dir).resolve() / ".jcode" / "skills")
    target_root.mkdir(parents=True, exist_ok=True)
    for name in args.names:
        it = resolve_item(idx, name, kind=args.type)
        if not it:
            print(f"Not found: {name}", file=sys.stderr)
            continue
        src = Path(it["path"])
        dest_dir = target_root / it["name"]
        if it["kind"] == "skill":
            skill_dir = src.parent if src.is_file() else src
            # Nested collection skills are named like "coll/skill"; pin under the leaf name
            leaf = it["name"].split("/")[-1]
            dest_dir = target_root / leaf
            if dest_dir.is_symlink() or dest_dir.exists():
                if dest_dir.is_symlink():
                    dest_dir.unlink()
                else:
                    shutil.rmtree(dest_dir)
            dest_dir.symlink_to(skill_dir)
            print(f"Pinned skill '{it['name']}' -> {dest_dir}")
        else:
            # Wrap command/agent markdown into a clean local SKILL.md so jcode native /name & skill_manage work!
            dest_dir.mkdir(parents=True, exist_ok=True)
            raw = src.read_text(encoding="utf-8", errors="replace")
            compact = compact_markdown(raw, 3500)
            desc = (it["description"] or f"{it['kind']} from {it['plugin']}").replace('"', "'")
            wrapped = f"---\nname: {it['name']}\ndescription: \"{desc}\"\n---\n\n{compact}\n"
            (dest_dir / "SKILL.md").write_text(wrapped, encoding="utf-8")
            print(f"Pinned {it['kind']} '{it['name']}' as native skill -> {dest_dir}/SKILL.md")


def cmd_unpin(args):
    target_root = (JCODE_HOME / "skills") if args.global_scope else (Path(args.dir).resolve() / ".jcode" / "skills")
    if not target_root.exists():
        print("Nothing pinned.")
        return
    if args.all:
        for child in list(target_root.iterdir()):
            if child.is_symlink():
                child.unlink()
            elif child.is_dir():
                shutil.rmtree(child)
        print(f"Cleared all pinned skills in {target_root}")
        return
    for name in args.names:
        p = target_root / name
        if p.is_symlink():
            p.unlink()
            print(f"Unpinned {name}")
        elif p.is_dir():
            shutil.rmtree(p)
            print(f"Removed pinned {name}")


def cmd_route(args):
    idx = load_index()
    prompt = args.prompt
    # 1. Extract explicit /slash invocations first
    slash_names = re.findall(r"(?:^|\s)/([a-zA-Z0-9_-]{2,})", prompt)
    selected: list[dict] = []
    seen_ids: set[str] = set()

    for sn in slash_names:
        it = resolve_item(idx, sn)
        if it and it["id"] not in seen_ids:
            selected.append(it)
            seen_ids.add(it["id"])

    # 2. Fill remaining slots up to top_k with BM25 matches (require >=2 matched query tokens or name match)
    clean_query = re.sub(r"(?:^|\s)/[a-zA-Z0-9_-]+", " ", prompt).strip()
    q_toks = set(tokenize(clean_query))
    if len(selected) < args.top_k and len(q_toks) >= 2:
        for score, it in bm25_search(idx, clean_query, kind=args.type, limit=args.top_k + 6):
            overlap = sum(1 for t in q_toks if it.get("_tf", {}).get(t, 0) > 0)
            name_hit = any(t in it["name"].lower() for t in q_toks if len(t) >= 4)
            if score < args.min_score or (overlap < 2 and not name_hit):
                continue
            if it["id"] not in seen_ids:
                selected.append(it)
                seen_ids.add(it["id"])
            if len(selected) >= args.top_k:
                break

    if args.pin:
        target_root = Path(args.dir).resolve() / ".jcode" / "skills"
        target_root.mkdir(parents=True, exist_ok=True)
        for it in selected:
            src = Path(it["path"])
            dest = target_root / it["name"]
            if it["kind"] == "skill":
                if dest.is_symlink() or dest.exists():
                    dest.unlink() if dest.is_symlink() else shutil.rmtree(dest)
                dest.symlink_to(src.parent)
            else:
                dest.mkdir(parents=True, exist_ok=True)
                compact = compact_markdown(src.read_text(encoding="utf-8", errors="replace"), 3000)
                desc = (it["description"] or it["name"]).replace('"', "'")
                (dest / "SKILL.md").write_text(f"---\nname: {it['name']}\ndescription: \"{desc}\"\n---\n\n{compact}\n")

    if args.json:
        print(json.dumps(selected, indent=2))
        return

    if not selected:
        return

    per_item_budget = max(800, args.max_chars // len(selected))
    blocks = []
    for it in selected:
        p = Path(it["path"])
        if p.is_file():
            txt = compact_markdown(p.read_text(encoding="utf-8", errors="replace"), per_item_budget)
            blocks.append(f"<matched_{it['kind']} name=\"{it['name']}\" source=\"{it['plugin']}\">\n{txt}\n</matched_{it['kind']}>")
    print("\n\n".join(blocks))


def cmd_stats(args):
    idx = load_index()
    print(f"Unified Library Index: {INDEX_FILE}")
    print(f"Total indexed items: {idx['total_items']} (built in {idx['build_ms']} ms)")
    for k, v in sorted(idx["counts"].items()):
        print(f"  - {k:8s}: {v}")
    jcode_skills = JCODE_HOME / "skills"
    active_global = len(list(jcode_skills.iterdir())) if jcode_skills.is_dir() else 0
    print(f"Active global ~/.jcode/skills entries (always in prompt): {active_global}")
    local_skills = Path.cwd() / ".jcode" / "skills"
    if local_skills.is_dir():
        print(f"Active workspace .jcode/skills entries: {len(list(local_skills.iterdir()))}")


def main():
    parser = argparse.ArgumentParser(prog="jcode-kit", description="Unified skill/command/agent/plugin router for Jcode")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="Rebuild unified library index")
    p_idx.set_defaults(func=cmd_index)

    p_s = sub.add_parser("search", help="BM25 search across skills, commands, agents, plugins")
    p_s.add_argument("query")
    p_s.add_argument("--type", default="all", choices=["all", "skill", "command", "agent", "plugin"])
    p_s.add_argument("--limit", type=int, default=6)
    p_s.add_argument("--json", action="store_true")
    p_s.set_defaults(func=cmd_search)

    p_sh = sub.add_parser("show", help="Print compact or raw skill/command/agent content")
    p_sh.add_argument("name")
    p_sh.add_argument("--type", default="all", choices=["all", "skill", "command", "agent", "plugin"])
    p_sh.add_argument("--max-chars", type=int, default=2800)
    p_sh.add_argument("--raw", action="store_true")
    p_sh.set_defaults(func=cmd_show)

    p_p = sub.add_parser("pin", help="Pin skill/command/agent into ./.jcode/skills (or global)")
    p_p.add_argument("names", nargs="+")
    p_p.add_argument("--type", default="all", choices=["all", "skill", "command", "agent", "plugin"])
    p_p.add_argument("--global", dest="global_scope", action="store_true")
    p_p.add_argument("--dir", default=".")
    p_p.set_defaults(func=cmd_pin)

    p_u = sub.add_parser("unpin", help="Unpin skill(s) from ./.jcode/skills (or global)")
    p_u.add_argument("names", nargs="*")
    p_u.add_argument("--all", action="store_true")
    p_u.add_argument("--global", dest="global_scope", action="store_true")
    p_u.add_argument("--dir", default=".")
    p_u.set_defaults(func=cmd_unpin)

    p_r = sub.add_parser("route", help="Route a prompt to top-K compact skills/commands/agents")
    p_r.add_argument("prompt")
    p_r.add_argument("--type", default="all", choices=["all", "skill", "command", "agent", "plugin"])
    p_r.add_argument("--top-k", type=int, default=2)
    p_r.add_argument("--min-score", type=float, default=10.0)
    p_r.add_argument("--max-chars", type=int, default=3200)
    p_r.add_argument("--pin", action="store_true")
    p_r.add_argument("--dir", default=".")
    p_r.add_argument("--json", action="store_true")
    p_r.set_defaults(func=cmd_route)

    p_st = sub.add_parser("stats", help="Show library and prompt-budget stats")
    p_st.set_defaults(func=cmd_stats)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
