---
name: graphify
description: "Build and query a persistent knowledge graph (code, docs, papers, images) with Leiden communities, god nodes, and honest EXTRACTED/INFERRED/AMBIGUOUS edges. Trigger: /graphify, or any architecture/codebase question when graphify-out/graph.json exists."
---

# /graphify (Jcode-Optimized)

Turn any folder of code, docs, papers, or images into a persistent, queryable knowledge graph (`graphify-out/graph.json`, `GRAPH_REPORT.md`, `graph.html`, optional Obsidian vault / wiki / SVG / GraphML / Neo4j).

## Environment (Pre-Installed)

- CLI: `/home/skadi/.local/bin/graphify` (`graphifyy` via `uv tool`, Python 3.14 + native Rust `graspologic-native` Leiden)
- Python: `/home/skadi/.local/share/uv/tools/graphifyy/bin/python`
- MCP server: `graphify` (configured in `~/.jcode/mcp.json`, multi-project LRU cache with warm trigram index, deferred loading)
- Detailed references in this skill's `references/` folder: `extraction-spec.md`, `query.md`, `update.md`, `exports.md`, `github-and-merge.md`, `add-watch.md`, `hooks.md`, `transcribe.md`

## Usage

```
/graphify                                             # build graph on current directory
/graphify <path>                                      # build graph on specific path
/graphify <path> --code-only                          # instant free AST-only build (no LLM tokens)
/graphify <path> --mode deep                          # thorough extraction, richer INFERRED edges
/graphify <path> --update                             # incremental update for changed files
/graphify <path> --force                              # full rebuild allowing graph shrink
/graphify <path> --directed                           # preserve edge direction
/graphify <path> --cluster-only                       # rerun Leiden clustering on existing graph
/graphify <path> --no-viz                             # report + JSON only (skip HTML)
/graphify <path> --obsidian [--obsidian-dir DIR]      # export Obsidian vault + graph.canvas
/graphify <path> --wiki                               # export agent-crawlable wiki/index.md
/graphify <path> --svg | --graphml | --neo4j          # extra exports
/graphify <path> --watch                              # auto-rebuild on file saves
/graphify https://github.com/<owner>/<repo>           # clone and graph a GitHub repo
/graphify add <url>                                   # fetch URL into ./raw and update graph
/graphify query "<question>" [--dfs] [--budget N]     # query existing graph
/graphify path "<A>" "<B>"                            # shortest path between concepts
/graphify explain "<concept>"                         # node details + neighbors
/graphify affected "<concept>"                        # reverse impact analysis
/graphify section "<heading>"                         # extract Markdown section text
```

## Fast Paths (Check First)

1. **`/graphify --help` or `-h`**: Print the `## Usage` block above and stop.
2. **Existing graph + codebase question**: If `graphify-out/graph.json` exists in cwd and the user is asking a question (not rebuilding), query immediately via the warm **MCP server** (preferred, sub-ms) or CLI:
   - **MCP (preferred)**: call `mcp` with `action: "search", server: "graphify"` once to inspect schemas, then `mcp` with `action: "call", server: "graphify", tool: "query_graph" | "get_node" | "get_neighbors" | "get_community" | "god_nodes" | "shortest_path" | "graph_stats"` and `arguments: {"project_path": "<absolute cwd>", ...}`.
   - **CLI fallback**:
     ```bash
     graphify query "<question>" --budget 2000
     graphify path "<A>" "<B>"
     graphify explain "<concept>"
     graphify affected "<concept>"
     graphify section "<heading>"
     graphify god-nodes --top 10
     ```
   - Read raw source files only for lines the graph points to.
3. **Code-only build or `--code-only` (fastest, 0 LLM tokens)**:
   ```bash
   graphify extract <path> --code-only
   ```
   This runs multi-worker tree-sitter AST extraction, native Leiden clustering, `GRAPH_REPORT.md`, `graph.json`, and `graph.html` in seconds with zero API cost.
4. **Incremental update after code edits**:
   ```bash
   graphify update <path>
   ```
5. **Auto-keep-fresh git hook**:
   ```bash
   graphify hook install
   ```

## Full Multimodal Pipeline (Code + Docs + Papers + Images)

Default `INPUT_PATH` to `.` if omitted. If a GitHub URL or multiple paths were given, read `references/github-and-merge.md` first.

Set `GPY=/home/skadi/.local/share/uv/tools/graphifyy/bin/python`.

### Step 1 - Detect Corpus

```bash
GPY=/home/skadi/.local/share/uv/tools/graphifyy/bin/python
mkdir -p graphify-out
"$GPY" -c "
import json, os
from pathlib import Path
from graphify.detect import detect
from graphify.paths import out_path
from graphify.watch import _read_build_excludes, _read_build_gitignore

root = Path('INPUT_PATH').resolve()
Path('graphify-out/.graphify_root').write_text(str(root), encoding='utf-8')
result = detect(root, extra_excludes=_read_build_excludes(out_path()), gitignore=_read_build_gitignore(out_path()))
Path('graphify-out/.graphify_detect.json').write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
print(json.dumps({
    'total_files': result['total_files'],
    'total_words': result['total_words'],
    'counts': {k: len(v) for k, v in result['files'].items() if v},
    'skipped_sensitive': result.get('skipped_sensitive', []),
}))
"
```

- If `total_files == 0`, stop and report no supported files found.
- If `total_words > 2_000_000` or `total_files > 500`, list the top 5 subdirectories by file count and ask which subfolder to target (or offer `--code-only` / `--no-cluster`).
- **Code-only fast path**: If `document`, `paper`, `image`, and `video` counts are all 0, run `graphify extract INPUT_PATH --code-only` directly and skip Steps 2-3!

### Step 2 - Parallel Structural (AST) + Semantic Extraction

- **Part A (AST, free)**: Run tree-sitter extraction on `files['code']` into `graphify-out/.graphify_ast.json` (or via `graphify.extract.extract`).
- **Part B (Semantic, docs/papers/images only)**:
  1. Check semantic cache first (`graphify.cache.check_semantic_cache`).
  2. Split uncached non-code files into chunks of ~20 files (1 image per chunk).
  3. **Use Jcode `swarm` (`action: "spawn"`)** in parallel lanes for multiple chunks (instead of reading files sequentially one by one). Follow the exact JSON schema and confidence rules in `references/extraction-spec.md`.
  4. Save new semantic nodes/edges via `graphify.cache.save_semantic_cache` and merge AST + semantic into `graphify-out/.graphify_extract.json`.

### Step 3 - Build, Cluster, Label, and Export

1. Build graph + Leiden clustering + `GRAPH_REPORT.md` + `graph.json` using `graphify.build.build_from_json`, `graphify.cluster.cluster`, `graphify.cluster.score_all`, `graphify.analyze`, `graphify.report.generate`, `graphify.export.to_json`.
2. Name each community in 2-5 plain words and regenerate `GRAPH_REPORT.md` and `graph.html` (skip HTML if `--no-viz` or `> 5000` nodes).
3. Run optional exports (`--obsidian`, `--wiki`, `--svg`, `--graphml`, `--neo4j`) via `graphify export <format>` or `references/exports.md`.
4. If `total_words > 5000`, run `graphify benchmark graphify-out/graph.json`.
5. Save manifest (`graphify.detect.save_manifest`) and remove temporary `.graphify_*.json` sidecars.

### Step 4 - Report to User

Present a concise summary with:
- Output path (`<abs_path>/graphify-out/`) and node/edge/community counts
- Top God Nodes, Surprising Connections, and Suggested Questions from `GRAPH_REPORT.md`
- Offer to trace the most interesting suggested question immediately via `graphify` MCP or CLI.

## Feedback Loop (Optional Work Memory)

After answering a graph query, you can persist validated answers back to the graph:
```bash
graphify save-result --question "<Q>" --answer "<A>" --nodes "<N1>" "<N2>" --outcome useful
graphify reflect --graph graphify-out/graph.json
```
