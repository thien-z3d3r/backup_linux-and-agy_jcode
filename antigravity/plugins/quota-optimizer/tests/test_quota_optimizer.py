#!/usr/bin/env python3
"""Unit and integration tests for quota-optimizer hooks, auditor, and manifests."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT / "hooks"))
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))

import quota_audit  # noqa: E402
import quota_hook  # noqa: E402


class TestQuotaHook(unittest.TestCase):
    def test_allows_small_unranged_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "small.py"
            p.write_text("print('hi')\n", encoding="utf-8")
            res = quota_hook.handle_pre_tool({
                "toolCall": {"name": "read_file", "args": {"Path": str(p)}}
            })
            self.assertEqual(res["decision"], "allow")

    def test_denies_large_unranged_read_and_allows_ranged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "big.log"
            p.write_bytes(b"x" * (120 * 1024))
            denied = quota_hook.handle_pre_tool({
                "toolCall": {"name": "read_file", "args": {"Path": str(p)}}
            })
            self.assertEqual(denied["decision"], "deny")
            self.assertIn("StartLine/EndLine", denied["reason"])

            allowed = quota_hook.handle_pre_tool({
                "toolCall": {
                    "name": "read_file",
                    "args": {"Path": str(p), "StartLine": 1, "EndLine": 50},
                }
            })
            self.assertEqual(allowed["decision"], "allow")

    def test_denies_lockfile_over_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "package-lock.json"
            p.write_bytes(b"{}" * 12000)  # 24 KB
            res = quota_hook.handle_pre_tool({
                "toolCall": {"name": "read_file", "args": {"Path": str(p)}}
            })
            self.assertEqual(res["decision"], "deny")

    def test_pre_invocation_tail_nudge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "transcript.jsonl"
            # Write > 40KB of earlier small steps to exercise O(1) tail seek
            padding = json.dumps({"step_index": 1, "input_tokens": 1000, "cache_read_tokens": 0})
            lines = [padding for _ in range(700)]
            lines.append(json.dumps({
                "step_index": 42,
                "input_tokens": 5000,
                "cache_read_tokens": 82000,
            }))
            t.write_text("\n".join(lines) + "\n", encoding="utf-8")

            # Non-interval invocation -> empty
            self.assertEqual(
                quota_hook.handle_pre_invocation({"invocationNum": 21, "transcriptPath": str(t)}),
                {},
            )
            # Threshold met -> concise nudge
            nudge = quota_hook.handle_pre_invocation({"invocationNum": 20, "transcriptPath": str(t)})
            msg = nudge["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("87k tokens", msg)
            self.assertIn("/compact", msg)

    def test_cli_fail_open_on_bad_stdin(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(PLUGIN_ROOT / "hooks" / "quota_hook.py"), "pre-tool"],
            input="{not-valid-json",
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(proc.stdout)["decision"], "allow")


class TestQuotaAudit(unittest.TestCase):
    def test_audit_transcript_and_spikes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "sess1" / ".system_generated" / "logs" / "transcript.jsonl"
            t.parent.mkdir(parents=True)
            entries = [
                {"step_index": 1, "model": "m1", "input_tokens": 20000, "cache_read_tokens": 0, "output_tokens": 100,
                 "tool_calls": [{"name": "read_file"}]},
                {"step_index": 2, "model": "m1", "input_tokens": 12000, "cache_read_tokens": 20000, "output_tokens": 150,
                 "tool_calls": [{"name": "run_command"}]},
            ]
            t.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")
            report = quota_audit.audit_transcript(t)
            self.assertEqual(report["steps"], 2)
            self.assertEqual(report["uncached_input_tokens"], 32000)
            self.assertEqual(report["cache_read_tokens"], 20000)
            self.assertEqual(report["output_tokens"], 250)
            self.assertEqual(len(report["spikes"]), 1)
            self.assertEqual(report["spikes"][0]["after_tools"], ["read_file"])

    def test_static_near_duplicate_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            cwd = Path(tmp) / "cwd"
            home.mkdir()
            cwd.mkdir()
            body = "\n".join(f"rule line {i}" for i in range(20))
            (home / "AGENTS.md").write_text(body, encoding="utf-8")
            (home / "GEMINI.md").write_text(body + "\nextra\n", encoding="utf-8")
            static = quota_audit.audit_static_context(home, cwd)
            self.assertEqual(len(static["near_duplicates"]), 1)
            self.assertGreater(static["near_duplicates"][0]["line_overlap_pct"], 90.0)


class TestPluginManifests(unittest.TestCase):
    def test_manifests_and_skills_valid(self) -> None:
        plugin_json = json.loads((PLUGIN_ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin_json["name"], "quota-optimizer")
        hooks_json = json.loads((PLUGIN_ROOT / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("quota-sentinel", hooks_json)

        for skill_name in ("quota-guard", "quota-audit", "quota-compact"):
            skill_md = (PLUGIN_ROOT / "skills" / skill_name / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(skill_md.startswith("---\n"))
            self.assertIn(f"name: {skill_name}\n", skill_md)
            self.assertIn("description:", skill_md)


if __name__ == "__main__":
    unittest.main()
