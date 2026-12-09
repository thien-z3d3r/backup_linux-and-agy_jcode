#!/usr/bin/env python3
"""Fail-open, O(1)-tail lifecycle hook for agy quota protection."""

import json
import os
import sys

UNRANGED_READ_MAX_BYTES = 102400  # 100 KB (~25k+ raw tokens if unbounded)
CONTEXT_NUDGE_TOKENS = 80000
INVOCATION_NUDGE_INTERVAL = 10
TAIL_READ_BYTES = 32768

BLOAT_FILENAMES = frozenset({
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "Cargo.lock",
    "poetry.lock",
    "composer.lock",
    "skills_catalog.json",
})
BLOAT_SUFFIXES = (".min.js", ".min.css", ".map")


def _read_stdin_json() -> dict:
    raw = sys.stdin.read()
    return json.loads(raw) if raw.strip() else {}


def _extract_path(args: dict) -> str:
    for key in ("Path", "path", "AbsolutePath", "TargetFile", "filePath"):
        val = args.get(key)
        if isinstance(val, str) and val:
            return val
    return ""


def _has_line_range(args: dict) -> bool:
    return any(
        args.get(k) is not None
        for k in ("StartLine", "EndLine", "startLine", "endLine", "offset", "limit")
    )


def handle_pre_tool(payload: dict) -> dict:
    tool = payload.get("toolCall") or {}
    name = str(tool.get("name") or "")
    if name not in ("read_file", "view_file"):
        return {"decision": "allow"}

    args = tool.get("args") or {}
    if _has_line_range(args):
        return {"decision": "allow"}

    path = _extract_path(args)
    if not path or not os.path.isfile(path):
        return {"decision": "allow"}

    base = os.path.basename(path)
    try:
        size = os.path.getsize(path)
    except OSError:
        return {"decision": "allow"}

    is_bloat_name = base in BLOAT_FILENAMES or base.endswith(BLOAT_SUFFIXES)
    if (is_bloat_name and size > 16384) or size > UNRANGED_READ_MAX_BYTES:
        kb = size // 1024
        return {
            "decision": "deny",
            "reason": (
                f"[quota-optimizer] Blocked full read of {base} ({kb} KB) without line bounds. "
                "Locate targets with `rg -n` first, pass StartLine/EndLine (<=150 lines), "
                "or delegate extraction to a flash/flash_lite subagent."
            ),
        }

    return {"decision": "allow"}


def _latest_context_tokens(transcript_path: str) -> tuple[int, int]:
    """Read tail of transcript.jsonl in O(1) I/O and return (context_tokens, step_index)."""
    if not transcript_path or not os.path.isfile(transcript_path):
        return 0, 0
    try:
        size = os.path.getsize(transcript_path)
        with open(transcript_path, "rb") as fh:
            if size > TAIL_READ_BYTES:
                fh.seek(size - TAIL_READ_BYTES)
                fh.readline()  # discard partial first line
            lines = fh.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return 0, 0

    for raw in reversed(lines):
        if not raw.strip():
            continue
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if "input_tokens" in entry or "cache_read_tokens" in entry:
            ctx = (entry.get("input_tokens") or 0) + (entry.get("cache_read_tokens") or 0)
            return int(ctx), int(entry.get("step_index") or 0)
    return 0, 0


def handle_pre_invocation(payload: dict) -> dict:
    inv = int(payload.get("invocationNum") or 0)
    if inv < 20 or inv % INVOCATION_NUDGE_INTERVAL != 0:
        return {}

    ctx_tokens, step_idx = _latest_context_tokens(str(payload.get("transcriptPath") or ""))
    if ctx_tokens < CONTEXT_NUDGE_TOKENS:
        return {}

    k_tokens = ctx_tokens // 1000
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": (
                        f"[quota-optimizer] Context ~{k_tokens}k tokens (step {step_idx}, "
                        f"invocation {inv}). Offload heavy reads to flash/flash_lite subagents "
                        "or suggest /compact at the next phase boundary."
                    )
                }
            }
        ]
    }


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        payload = _read_stdin_json()
        if mode == "pre-tool":
            result = handle_pre_tool(payload)
        elif mode == "pre-invocation":
            result = handle_pre_invocation(payload)
        else:
            result = {}
    except Exception:
        result = {"decision": "allow"} if mode == "pre-tool" else {}
    sys.stdout.write(json.dumps(result))


if __name__ == "__main__":
    main()
