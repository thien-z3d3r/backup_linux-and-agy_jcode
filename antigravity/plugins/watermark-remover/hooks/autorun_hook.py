#!/usr/bin/env python3
"""Autorun watermark & rubbish cleaner hook for jcode, Antigravity, and Claude Code.

Fail-open, zero-.bak, atomic-write post-tool cleaner backed by
claude-watermark-remover's stdlib modules.
"""

from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

MAX_AUTORUN_BYTES = 10 * 1024 * 1024  # 10 MiB cap for synchronous hooks

SKIP_DIR_PARTS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "node_modules",
        "__pycache__",
        ".venv",
        "venv",
        ".pytest_cache",
        ".mypy_cache",
        ".tox",
        "fixtures",
        "testdata",
    }
)

CONFIG_DIR_PARTS = frozenset(
    {
        ".agents",
        ".jcode",
        ".claude",
        ".gemini",
        "jcode_cfg",
        "ag_config_thien",
        "skills",
        "plugins",
        "commands",
        "agents",
    }
)

PROSE_EXTS = frozenset({".md", ".markdown", ".mdx", ".txt", ".text", ".html", ".htm"})

STRICT_PROVENANCE_FM_KEYS = frozenset(
    {
        "ai",
        "ai_generated",
        "ai-generated",
        "ai_tool",
        "ai_model",
        "ai_assisted",
        "generated_by",
        "generatedby",
        "generated_with",
        "c2pa",
        "content_credentials",
        "contentcredentials",
        "provenance",
        "digital_source_type",
        "digitalsourcetype",
        "created_with",
        "createdwith",
    }
)

_FM_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
_HTML_STRIP_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>|<[^>]+>", re.I | re.S)
_PATCH_HEADER_RE = re.compile(
    r"^(?:\*\*\* (?:Update|Add) File: |\+\+\+ (?:b/)?)(.+)$", re.M
)


def _resolve_scripts_dir() -> Path | None:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[1] / "skills" / "remove-claude-marks" / "scripts",
        Path.home() / ".local" / "share" / "claude-watermark-remover" / "skills" / "remove-claude-marks" / "scripts",
        Path.home() / ".claude" / "skills" / "remove-claude-marks" / "scripts",
        Path.home() / "jcode_cfg" / "skills" / "remove-claude-marks" / "scripts",
    ]
    for cand in candidates:
        if (cand / "text_unicode.py").is_file():
            return cand
    return None


SCRIPTS_DIR = _resolve_scripts_dir()
if SCRIPTS_DIR is not None and str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import looks_binary, safe_write_bytes, safe_write_text, which  # noqa: E402
from container_meta import (  # noqa: E402
    AI_META_NAME_RE,
    _GENERATOR_AI_RE,
    clean_docx,
    clean_html,
    clean_odt,
    clean_pdf,
    clean_svg,
    detect_container_format,
    inspect_container,
)
from format_dispatch import classify  # noqa: E402
from image_meta import clean_image, inspect_image  # noqa: E402
from score_stylometry import score_text_stylometry  # noqa: E402
from text_unicode import clean_text, inspect_text  # noqa: E402


def _excluded_prefixes() -> tuple[Path, ...]:
    home = Path.home()
    return (
        home / ".local" / "share" / "claude-watermark-remover",
        home / ".jcode" / "sessions",
        home / ".jcode" / "logs",
        home / ".jcode" / "scratch",
        home / ".jcode" / "cache",
        home / ".jcode" / "stats",
        home / ".gemini" / "antigravity" / "conversations",
        home / ".gemini" / "antigravity" / "brain",
        home / ".gemini" / "antigravity-cli" / "conversations",
        home / ".gemini" / "antigravity-cli" / "brain",
        home / ".claude" / "projects",
        home / ".claude" / "sessions",
        home / ".claude" / "cache",
    )


def _is_excluded_path(path: Path) -> bool:
    if not path.exists() or path.is_symlink() or not path.is_file():
        return True
    try:
        size = path.stat().st_size
    except OSError:
        return True
    if size == 0 or size > MAX_AUTORUN_BYTES:
        return True

    try:
        resolved = path.resolve()
    except OSError:
        return True

    if any(part in SKIP_DIR_PARTS for part in resolved.parts):
        return True

    for prefix in _excluded_prefixes():
        try:
            resolved.relative_to(prefix.resolve())
            return True
        except ValueError:
            continue
    return False


def _is_agent_config_path(path: Path) -> bool:
    if path.name == "SKILL.md":
        return True
    return any(part in CONFIG_DIR_PARTS for part in path.parts)


def _read_stdin_json() -> dict[str, Any]:
    try:
        raw = sys.stdin.read()
    except Exception:
        return {}
    if not raw or not raw.strip():
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _resolve_candidate(raw_path: str, cwd: str | None) -> Path | None:
    s = raw_path.strip()
    if not s or s == "/dev/null":
        return None
    p = Path(s).expanduser()
    if not p.is_absolute() and cwd:
        p = Path(cwd).expanduser() / p
    return p


def _extract_paths_from_dict(obj: Any, cwd: str | None, out: list[Path]) -> None:
    if not isinstance(obj, dict):
        return
    for key in (
        "TargetFile",
        "AbsolutePath",
        "Path",
        "path",
        "file_path",
        "filePath",
        "FilePath",
        "target_file",
        "notebook_path",
    ):
        val = obj.get(key)
        if isinstance(val, str):
            p = _resolve_candidate(val, cwd)
            if p is not None:
                out.append(p)
    for key in ("paths", "files"):
        val = obj.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    p = _resolve_candidate(item, cwd)
                    if p is not None:
                        out.append(p)
                elif isinstance(item, dict):
                    _extract_paths_from_dict(item, cwd, out)
    patch_text = obj.get("patch_text")
    if isinstance(patch_text, str):
        for m in _PATCH_HEADER_RE.finditer(patch_text):
            p = _resolve_candidate(m.group(1), cwd)
            if p is not None:
                out.append(p)
    tool_calls = obj.get("tool_calls")
    if isinstance(tool_calls, list):
        for tc in tool_calls:
            _extract_paths_from_dict(tc, cwd, out)


def _dedupe_paths(paths: list[Path]) -> list[Path]:
    seen: set[str] = set()
    unique: list[Path] = []
    for p in paths:
        key = str(p)
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def _collect_targets(mode: str) -> list[Path]:
    payload = _read_stdin_json()
    paths: list[Path] = []

    if mode == "jcode":
        cwd = os.environ.get("JCODE_HOOK_CWD") or payload.get("cwd") or os.getcwd()
        touched = os.environ.get("JCODE_HOOK_TOUCHED_PATHS", "")
        for line in touched.splitlines():
            p = _resolve_candidate(line, cwd)
            if p is not None:
                paths.append(p)
        _extract_paths_from_dict(payload, cwd, paths)
        return _dedupe_paths(paths)

    if mode == "antigravity":
        if payload.get("error"):
            return []
        tool = payload.get("toolCall") or {}
        name = str(tool.get("name") or "")
        allowed = {
            "write_to_file",
            "replace_file_content",
            "multi_replace_file_content",
            "edit_file",
            "write_file",
            "create_file",
            "str_replace_editor",
            "code_action",
            "file_change",
            "notebook_edit",
            "edit_notebook",
        }
        if name and name not in allowed:
            return []
        cwd = payload.get("cwd") or os.getcwd()
        _extract_paths_from_dict(tool.get("args") or {}, cwd, paths)
        return _dedupe_paths(paths)

    if mode == "claude":
        name = str(payload.get("tool_name") or "")
        if name and name not in {"Write", "Edit", "MultiEdit", "NotebookEdit"}:
            return []
        cwd = payload.get("cwd") or os.getcwd()
        _extract_paths_from_dict(payload.get("tool_input") or {}, cwd, paths)
        return _dedupe_paths(paths)

    return []


def _clean_markdown_autorun(text: str) -> tuple[str, list[str]]:
    """Conservative frontmatter cleaner for autorun: drops explicit AI provenance keys only."""
    m = _FM_RE.match(text)
    if not m:
        return text, []
    block = m.group(1)
    body = text[m.end() :]
    kept: list[str] = []
    actions: list[str] = []
    dropping = False

    for line in block.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            if not dropping:
                kept.append(line)
            continue
        if line[0] in (" ", "\t", "-"):
            if not dropping:
                kept.append(line)
            continue
        km = re.match(r"^([A-Za-z0-9_.-]+)\s*:", line)
        if not km:
            dropping = False
            kept.append(line)
            continue
        key = km.group(1)
        val = line.split(":", 1)[1] if ":" in line else ""
        klow = key.lower()
        is_ai_generator = klow == "generator" and bool(
            AI_META_NAME_RE.search(val) or _GENERATOR_AI_RE.search(val)
        )
        if klow in STRICT_PROVENANCE_FM_KEYS or is_ai_generator:
            actions.append(f"drop frontmatter key: {key}")
            dropping = True
            continue
        dropping = False
        kept.append(line)

    if not actions:
        return text, []

    new_block = "\n".join(kept).strip("\n")
    if new_block:
        out = f"---\n{new_block}\n---\n{body}"
    else:
        out = body.lstrip("\n")
        actions.append("removed empty frontmatter block")
    return out, actions


def _format_layer_a_summary(stats: dict[str, Any]) -> str:
    parts: list[str] = []
    if stats.get("removed_count"):
        parts.append(f"removed {stats['removed_count']} invisible char(s)")
    if stats.get("replaced_count"):
        parts.append(f"normalized {stats['replaced_count']} exotic space(s)")
    return ", ".join(parts)


def _stylometry_advisory(path: Path, text: str, is_html: bool = False) -> str | None:
    if path.suffix.lower() not in PROSE_EXTS or _is_agent_config_path(path):
        return None
    sample = _HTML_STRIP_RE.sub(" ", text) if is_html else text
    report = score_text_stylometry(sample, path=str(path))
    if report.status != "ok":
        return None
    if report.score >= 0.65 or len(report.matched_markers) >= 2:
        markers = ", ".join(m["phrase"] for m in report.matched_markers[:4])
        detail = f"markers: {markers}" if markers else f"uniform cadence CV={report.burstiness_cv:.2f}"
        return (
            f"stylometry flagged AI cadence in {path.name} "
            f"(score={report.score:.2f}, {detail}); consider Layer B prose polish"
        )
    return None


def _docx_or_odt_has_layer_a(raw: bytes, fmt: str) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            for info in zf.infolist():
                name = info.filename
                if fmt == "docx" and name.startswith("word/") and name.endswith(".xml"):
                    txt = zf.read(name).decode("utf-8", errors="replace")
                    if inspect_text(txt).suspicious_total > 0:
                        return True
                elif fmt == "odt" and name == "content.xml":
                    txt = zf.read(name).decode("utf-8", errors="replace")
                    if inspect_text(txt).suspicious_total > 0:
                        return True
    except Exception:
        return False
    return False


def _process_file(path: Path) -> tuple[list[str], list[str]]:
    """Return (cleaned_actions, advisory_notes) for one file."""
    actions: list[str] = []
    notes: list[str] = []

    kind = classify(path)

    if kind == "text":
        raw = path.read_bytes()
        if looks_binary(raw) is not None:
            return actions, notes
        text = raw.decode("utf-8", errors="surrogateescape")
        cleaned, stats = clean_text(text)
        if cleaned != text:
            safe_write_text(path, cleaned)
            summary = _format_layer_a_summary(stats)
            if summary:
                actions.append(summary)
        adv = _stylometry_advisory(path, cleaned, is_html=False)
        if adv:
            notes.append(adv)
        return actions, notes

    if kind == "image":
        report = inspect_image(path)
        if not (report.has_c2pa or report.has_ai_metadata):
            return actions, notes
        raw = path.read_bytes()
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{path.name}.", suffix=path.suffix, dir=str(path.parent)
        )
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            res = clean_image(path, tmp_path, strip_all_metadata=False)
            new_bytes = tmp_path.read_bytes()
            if new_bytes != raw:
                os.replace(tmp_path, path)
                actions.extend(res.get("actions") or ["stripped image AI/C2PA metadata"])
            else:
                tmp_path.unlink(missing_ok=True)
        except Exception:
            tmp_path.unlink(missing_ok=True)
        return actions, notes

    # Container
    raw = path.read_bytes()
    fmt = detect_container_format(path, raw)

    if fmt == "markdown":
        text = raw.decode("utf-8", errors="surrogateescape")
        cur = text
        if not _is_agent_config_path(path):
            cur, fm_actions = _clean_markdown_autorun(cur)
            actions.extend(fm_actions)
        cur2, stats = clean_text(cur)
        if cur2 != cur:
            summary = _format_layer_a_summary(stats)
            if summary:
                actions.append(summary)
            cur = cur2
        if cur != text:
            safe_write_text(path, cur)
        adv = _stylometry_advisory(path, cur, is_html=False)
        if adv:
            notes.append(adv)
        return actions, notes

    if fmt == "html":
        text = raw.decode("utf-8", errors="surrogateescape")
        cur, html_actions = clean_html(text)
        real_html_actions = [a for a in html_actions if not a.startswith("no HTML")]
        actions.extend(real_html_actions)
        cur2, stats = clean_text(cur)
        if cur2 != cur:
            summary = _format_layer_a_summary(stats)
            if summary:
                actions.append(summary)
            cur = cur2
        if cur != text:
            safe_write_text(path, cur)
        adv = _stylometry_advisory(path, cur, is_html=True)
        if adv:
            notes.append(adv)
        return actions, notes

    if fmt == "svg":
        cleaned_bytes, svg_actions = clean_svg(raw)
        real_svg_actions = [a for a in svg_actions if not a.startswith("no SVG")]
        svg_text = cleaned_bytes.decode("utf-8", errors="surrogateescape")
        svg_text2, stats = clean_text(svg_text)
        if svg_text2 != svg_text:
            cleaned_bytes = svg_text2.encode("utf-8", errors="surrogateescape")
            summary = _format_layer_a_summary(stats)
            if summary:
                real_svg_actions.append(summary)
        if cleaned_bytes != raw:
            safe_write_bytes(path, cleaned_bytes)
            actions.extend(real_svg_actions or ["cleaned SVG metadata"])
        return actions, notes

    if fmt in ("docx", "odt"):
        rep = inspect_container(path)
        needs_clean = rep.has_c2pa or rep.has_ai_metadata or _docx_or_odt_has_layer_a(raw, fmt)
        if not needs_clean:
            return actions, notes
        if fmt == "docx":
            cleaned_bytes, doc_actions = clean_docx(raw, also_layer_a_text=True)
        else:
            cleaned_bytes, doc_actions = clean_odt(raw, also_layer_a_text=True)
        if cleaned_bytes != raw:
            safe_write_bytes(path, cleaned_bytes)
            actions.extend(
                [a for a in doc_actions if not a.startswith("no ")] or [f"cleaned {fmt.upper()} metadata"]
            )
        return actions, notes

    if fmt == "pdf":
        rep = inspect_container(path)
        if not (rep.has_c2pa or rep.has_ai_metadata):
            return actions, notes
        if which("exiftool") and which("qpdf"):
            fd, tmp_name = tempfile.mkstemp(
                prefix=f".{path.name}.", suffix=".pdf", dir=str(path.parent)
            )
            os.close(fd)
            tmp_path = Path(tmp_name)
            try:
                pdf_actions, meta = clean_pdf(path, tmp_path)
                if not meta.get("degraded") and tmp_path.is_file():
                    new_bytes = tmp_path.read_bytes()
                    if new_bytes != raw:
                        os.replace(tmp_path, path)
                        actions.extend(pdf_actions)
                    else:
                        tmp_path.unlink(missing_ok=True)
                else:
                    tmp_path.unlink(missing_ok=True)
            except Exception:
                tmp_path.unlink(missing_ok=True)
        else:
            notes.append(
                f"PDF {path.name} has AI/C2PA metadata; install exiftool + qpdf for structural PDF strip"
            )
        return actions, notes

    return actions, notes


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "jcode"
    messages: list[str] = []

    try:
        if SCRIPTS_DIR is not None:
            for path in _collect_targets(mode):
                if _is_excluded_path(path):
                    continue
                actions, notes = _process_file(path)
                if actions:
                    messages.append(f"[watermark-remover] Cleaned {path}: {'; '.join(actions)}")
                for note in notes:
                    messages.append(f"[watermark-remover] {note}")
    except Exception:
        messages = []

    if mode == "antigravity":
        sys.stdout.write("{}")
        return 0

    if mode == "claude":
        if messages:
            sys.stdout.write(
                json.dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "PostToolUse",
                            "additionalContext": "\n".join(messages),
                        }
                    }
                )
            )
        return 0

    # jcode post_tool_feedback: plain stdout appended under [post_tool_feedback]
    if messages:
        sys.stdout.write("\n".join(messages) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
