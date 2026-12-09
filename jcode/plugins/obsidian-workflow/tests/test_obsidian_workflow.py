#!/usr/bin/env python3
"""Unit and stdio MCP integration tests for the obsidian-workflow plugin."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_DIR))
from engine import ObsidianWorkflowEngine

REAL_VAULT = Path("/home/skadi/Documents/Obsidian Vault")
REAL_WF = REAL_VAULT / "Agentic Workflows"


class TestObsidianWorkflowEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.tmp_vault = Path(self.tmpdir.name) / "Obsidian Vault"
        shutil.copytree(REAL_WF, self.tmp_vault / "Agentic Workflows")
        self.engine = ObsidianWorkflowEngine(vault_path=self.tmp_vault)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_list_and_read_aliases(self) -> None:
        listing = self.engine.list_workflows()
        self.assertGreaterEqual(listing["total_files"], 20)
        self.assertIn("modules", listing["groups"])

        hub = self.engine.read_workflow("hub", max_chars=500)
        self.assertTrue(hub["truncated"])
        self.assertIn("Agentic Workflow Hub", hub["content"])

        m3_sec = self.engine.read_workflow("m3", section="VRAM")
        self.assertIn("RTX 5060", m3_sec["content"])

    def test_playbook_extraction(self) -> None:
        pb_list = self.engine.get_playbook("list")
        self.assertEqual(len(pb_list["playbooks"]), 8)

        pb4 = self.engine.get_playbook("4")
        self.assertEqual(pb4["number"], 4)
        self.assertIn("## Phase Snapshot", pb4["content"])

        pb7 = self.engine.get_playbook("xml")
        self.assertEqual(pb7["number"], 7)

    def test_create_update_list_runs_and_kpis(self) -> None:
        created = self.engine.create_run(
            title="Test Local Fix",
            profile="local-model-lean",
            goal="Fix null check in parser",
            target_files=["src/parser.py"],
            done_command="pytest -q",
            git_checkpoint="abc1234",
        )
        self.assertTrue(created["created"])
        run_id = created["run_id"]
        self.assertTrue(run_id.startswith("LOCAL-"))

        updated = self.engine.update_run(
            run_id,
            updates={
                "status": "completed",
                "tokens_input": 7200,
                "tokens_cached": 3600,
                "tokens_output": 800,
                "qa_verdict": "PASS",
            },
            append_markdown="## Summary\nAll green.",
        )
        self.assertEqual(updated["frontmatter"]["tokens_total"], 8000)
        self.assertEqual(updated["frontmatter"]["cache_hit_pct"], 50.0)
        self.assertEqual(updated["frontmatter"]["status"], "completed")

        runs = self.engine.list_runs()
        self.assertGreaterEqual(runs["kpis"]["total_runs"], 3)
        self.assertTrue(any(r["run_id"] == run_id for r in runs["runs"]))

    def test_create_spec_and_compound_lesson(self) -> None:
        spec = self.engine.create_spec(
            title="OAuth Refresh",
            objective="Auto-refresh expired tokens",
            constraints=["No new dependencies"],
        )
        self.assertTrue(spec["created"])
        self.assertTrue((self.tmp_vault / spec["path"]).exists())

        lesson = self.engine.append_compound_lesson("Always cap num_ctx at 16k on 8GB VRAM", category="vram")
        self.assertTrue(lesson["logged"])
        self.assertTrue((self.tmp_vault / lesson["path"]).exists())

    def test_read_canvas_search_and_validate(self) -> None:
        canvas = self.engine.read_canvas("cloud")
        self.assertEqual(canvas["node_count"], 23)
        self.assertGreater(canvas["edge_count"], 0)

        hits = self.engine.search_vault("Lethal Trifecta")
        self.assertGreater(len(hits["hits"]), 0)

        val = self.engine.validate_workflows()
        self.assertTrue(val["ok"], f"Validation failed: {val}")

    def test_path_traversal_blocked(self) -> None:
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.engine.read_workflow("../../etc/passwd")

    def test_mcp_stdio_protocol_roundtrip(self) -> None:
        env = os.environ.copy()
        env["OBSIDIAN_VAULT_PATH"] = str(self.tmp_vault)
        proc = subprocess.Popen(
            [sys.executable, str(PLUGIN_DIR / "server.py")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        assert proc.stdin and proc.stdout
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_playbook", "arguments": {"query": "7"}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "validate_workflows", "arguments": {}}},
        ]
        for req in requests:
            proc.stdin.write(json.dumps(req) + "\n")
        proc.stdin.flush()
        proc.stdin.close()

        lines = [line.strip() for line in proc.stdout.readlines() if line.strip()]
        proc.wait(timeout=5)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(len(lines), 4)

        init_resp = json.loads(lines[0])
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "obsidian-workflow")

        list_resp = json.loads(lines[1])
        tool_names = {t["name"] for t in list_resp["result"]["tools"]}
        self.assertIn("create_run", tool_names)
        self.assertIn("get_playbook", tool_names)
        self.assertEqual(len(tool_names), 11)

        pb_resp = json.loads(lines[2])
        self.assertFalse(pb_resp["result"]["isError"])
        pb_payload = json.loads(pb_resp["result"]["content"][0]["text"])
        self.assertEqual(pb_payload["number"], 7)

        val_resp = json.loads(lines[3])
        val_payload = json.loads(val_resp["result"]["content"][0]["text"])
        self.assertTrue(val_payload["ok"])


if __name__ == "__main__":
    unittest.main()
