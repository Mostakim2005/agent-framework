"""Unit tests for manifest v2 harness registry, detection, MCP adapters, doctor filtering, and ci_validate."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "ecosystem" / "scripts"))

import ecosystem_common  # noqa: E402
import ecosystem_doctor  # noqa: E402
import mcp_adapters  # noqa: E402


class HarnessAdaptersTests(unittest.TestCase):
    def test_load_harness_registry_live_v2_and_v1_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            reg = ecosystem_common.load_harness_registry(home=base)
            self.assertEqual(
                set(reg.keys()),
                {"antigravity", "deepseek-harness", "opencode", "commandcode", "codex", "freebuff"},
            )
            self.assertTrue(reg["antigravity"]["capabilities"]["structured_question"])
            self.assertEqual(reg["antigravity"]["mcp"]["format"], "antigravity_json")
            self.assertEqual(reg["deepseek-harness"]["mcp"]["format"], "none")
            self.assertEqual(reg["codex"]["mcp"]["config_path"], base / ".codex" / "config.toml")

            v1_manifest = {
                "schema_version": 1,
                "harnesses": {
                    "Antigravity": {
                        "agents_target": ".gemini/AGENTS.md",
                        "skills_root": ".gemini/config/skills",
                        "plugins_root": ".gemini/config/plugins",
                        "mcp_config": ".gemini/config/mcp_config.json",
                    },
                    "LegacyText": {
                        "agents_target": ".legacy/AGENTS.md",
                    },
                },
            }
            v1_reg = ecosystem_common.load_harness_registry(home=base, manifest=v1_manifest)
            self.assertEqual(v1_reg["antigravity"]["mcp"]["format"], "antigravity_json")
            self.assertEqual(v1_reg["legacytext"]["mcp"]["format"], "none")
            self.assertEqual(v1_reg["legacytext"]["plugin_sync_mode"], "none")

    def test_detect_active_harness_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            res_explicit = ecosystem_common.detect_active_harness(
                explicit="Codex",
                env={"AGENT_HARNESS": "opencode", "ANTIGRAVITY_SESSION": "1"},
                home=base,
            )
            self.assertEqual(res_explicit["id"], "codex")
            self.assertEqual(res_explicit["detected_via"], "explicit")

            res_agent_env = ecosystem_common.detect_active_harness(
                env={"AGENT_HARNESS": "opencode", "ANTIGRAVITY_SESSION": "1"},
                home=base,
            )
            self.assertEqual(res_agent_env["id"], "opencode")
            self.assertEqual(res_agent_env["detected_via"], "env:AGENT_HARNESS")

            res_host_env = ecosystem_common.detect_active_harness(
                env={"ANTIGRAVITY_SESSION": "1"},
                home=base,
            )
            self.assertEqual(res_host_env["id"], "antigravity")
            self.assertEqual(res_host_env["detected_via"], "env:ANTIGRAVITY_SESSION")

            res_generic = ecosystem_common.detect_active_harness(env={}, home=base)
            self.assertEqual(res_generic["id"], "generic")
            self.assertEqual(res_generic["detected_via"], "fallback")
            self.assertFalse(res_generic["capabilities"]["structured_question"])

    def test_all_five_mcp_adapters_sync_and_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            core = {
                "serena": {"kind": "stdio", "command": sys.executable, "args": ["-V"]},
                "gitnexus": {"kind": "stdio", "command": sys.executable, "args": ["-c", "pass"]},
                "context7": {"kind": "http", "url": "https://mcp.context7.com/mcp"},
            }
            eco = {"rag-manager": {"kind": "http", "url": "http://127.0.0.1:27130/mcp", "headers": {"Authorization": "Bearer x"}}}

            # 1. AntigravityJsonAdapter (skips context7; detects plugin_provided_core)
            ag_cfg = base / ".gemini" / "config" / "mcp_config.json"
            c7_dir = base / ".gemini" / "config" / "plugins" / "context7"
            c7_dir.mkdir(parents=True, exist_ok=True)
            ag_harness = {
                "id": "antigravity",
                "mcp": {"skip_core": ["context7"], "plugin_provided_core": {"context7": c7_dir}, "orphan_dirs": []},
            }
            ag_res = mcp_adapters.get_adapter("antigravity_json").sync(
                ag_cfg, ag_harness, core, eco,
                wire_ecosystem=True, clean_dead=False, clean_orphans=False, dry_run=False, backup_fn=lambda *_: None,
            )
            self.assertIn("synced:serena", ag_res["actions"])
            self.assertNotIn("context7", json.loads(ag_cfg.read_text(encoding="utf-8"))["mcpServers"])
            _, ag_present = mcp_adapters.get_adapter("antigravity_json").audit(
                ag_cfg, ag_harness, {"serena", "gitnexus", "context7"},
                probe_http_fn=lambda *_: ("ok", "200"), check_cmd_fn=lambda *_: True,
            )
            self.assertEqual(ag_present, {"serena", "gitnexus", "context7"})

            # 2. OpenCodeJsonAdapter (preserves enabled: false)
            oc_cfg = base / ".config" / "opencode" / "opencode.json"
            oc_cfg.parent.mkdir(parents=True, exist_ok=True)
            oc_cfg.write_text(json.dumps({"mcp": {"context7": {"type": "remote", "url": "x", "enabled": False}}}), encoding="utf-8")
            mcp_adapters.get_adapter("opencode_json").sync(
                oc_cfg, {"id": "opencode"}, core, {},
                wire_ecosystem=False, clean_dead=False, clean_orphans=False, dry_run=False, backup_fn=lambda *_: None,
            )
            oc_data = json.loads(oc_cfg.read_text(encoding="utf-8"))
            self.assertFalse(oc_data["mcp"]["context7"]["enabled"])

            # 3. CodexTomlAdapter
            cx_cfg = base / ".codex" / "config.toml"
            cx_cfg.parent.mkdir(parents=True, exist_ok=True)
            cx_cfg.write_text('model = "gpt-5"\n', encoding="utf-8")
            mcp_adapters.get_adapter("codex_toml").sync(
                cx_cfg, {"id": "codex"}, core, {},
                wire_ecosystem=False, clean_dead=False, clean_orphans=False, dry_run=False, backup_fn=lambda *_: None,
            )
            cx_txt = cx_cfg.read_text(encoding="utf-8")
            self.assertIn('model = "gpt-5"', cx_txt)
            _, cx_present = mcp_adapters.get_adapter("codex_toml").audit(
                cx_cfg, {"id": "codex"}, {"serena", "gitnexus", "context7"},
                probe_http_fn=lambda *_: ("ok", "200"), check_cmd_fn=lambda *_: True,
            )
            self.assertEqual(cx_present, {"serena", "gitnexus", "context7"})

            # 4. StandardMcpJsonAdapter (clean_dead + stdio + http)
            std_cfg = base / ".std" / "mcp.json"
            std_cfg.parent.mkdir(parents=True, exist_ok=True)
            std_cfg.write_text(json.dumps({"mcpServers": {"dead": {"command": str(base / "missing.exe")}}}), encoding="utf-8")
            std_res = mcp_adapters.get_adapter("standard_mcp_json").sync(
                std_cfg, {"id": "std"}, core, eco,
                wire_ecosystem=True, clean_dead=True, clean_orphans=False, dry_run=False, backup_fn=lambda *_: None,
            )
            self.assertIn("removed_dead:dead", std_res["actions"])
            std_checked, std_present = mcp_adapters.get_adapter("standard_mcp_json").audit(
                std_cfg, {"id": "std"}, {"serena", "gitnexus", "context7"},
                probe_http_fn=lambda *_: ("ok", "200"), check_cmd_fn=lambda *_: True,
            )
            self.assertEqual(std_present, {"serena", "gitnexus", "context7"})
            self.assertTrue(any(item["name"] == "rag-manager" for item in std_checked))

            # 5. NoopMcpAdapter
            noop = mcp_adapters.get_adapter("none")
            noop_res = noop.sync(
                None, {"id": "freebuff"}, core, eco,
                wire_ecosystem=True, clean_dead=True, clean_orphans=True, dry_run=False, backup_fn=lambda *_: None,
            )
            self.assertEqual(noop_res["skipped"], "mcp_unsupported")
            self.assertEqual(noop.audit(None, {"id": "freebuff"}, {"serena"}, probe_http_fn=lambda *_: ("ok", "200"), check_cmd_fn=lambda *_: True), ([], set()))

    def test_ecosystem_doctor_skips_none_harnesses_in_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            ag_cfg = base / ".gemini" / "config" / "mcp_config.json"
            ag_cfg.parent.mkdir(parents=True, exist_ok=True)
            ag_cfg.write_text(json.dumps({"mcpServers": {"serena": {"command": sys.executable}}}), encoding="utf-8")
            fake_manifest = {
                "schema_version": 2,
                "harnesses": {
                    "Antigravity": {"id": "antigravity", "mcp": {"format": "antigravity_json", "config_path": ".gemini/config/mcp_config.json"}},
                    "DeepSeekHarness": {"id": "deepseek-harness", "mcp": {"format": "none", "config_path": None}},
                    "CommandCode": {"id": "commandcode", "mcp": {"format": "none", "config_path": None}},
                    "Freebuff": {"id": "freebuff", "mcp": {"format": "none", "config_path": None}},
                },
            }
            with mock.patch.object(ecosystem_doctor, "check_gitnexus_repos", return_value={"installed": False, "status": "warn", "detail": "mock"}):
                audit = ecosystem_doctor.audit_mcps(home=base, manifest=fake_manifest)
            self.assertIn("antigravity", audit["harness_core_missing"])
            self.assertNotIn("deepseek-harness", audit["harness_core_missing"])
            self.assertNotIn("commandcode", audit["harness_core_missing"])
            self.assertNotIn("freebuff", audit["harness_core_missing"])

    def test_ci_validate_passes_on_live_repo(self) -> None:
        proc = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "ci_validate.py")], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
