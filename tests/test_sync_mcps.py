"""Unit tests for sync_mcps.py and ecosystem_common.py (stdlib unittest)."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "ecosystem" / "scripts"))

import ecosystem_common  # noqa: E402
import sync_mcps  # noqa: E402


class SyncMcpsTests(unittest.TestCase):
    def test_write_text_atomic_no_bom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "sub" / "cfg.json"
            ecosystem_common.write_text_atomic_no_bom(target, '{"ok": true}\n')
            raw = target.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
            self.assertEqual(json.loads(raw.decode("utf-8")), {"ok": True})

    def test_sync_antigravity_opencode_codex_with_ecosystem_wire(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            ag_cfg = base / ".gemini" / "config" / "mcp_config.json"
            oc_cfg = base / ".config" / "opencode" / "opencode.json"
            cx_cfg = base / ".codex" / "config.toml"
            oc_cfg.parent.mkdir(parents=True, exist_ok=True)
            cx_cfg.parent.mkdir(parents=True, exist_ok=True)

            core = {
                "serena": {"kind": "stdio", "command": "serena", "args": ["start-mcp-server"]},
                "context7": {"kind": "http", "url": "https://mcp.context7.com/mcp"},
            }
            fake_eco = {
                "rag-manager": {"kind": "stdio", "command": "python", "args": ["proxy.py", "--server", "rag-manager"]}
            }

            with (
                mock.patch.object(sync_mcps, "ANTIGRAVITY_MCP", ag_cfg),
                mock.patch.object(sync_mcps, "OPENCODE_CFG", oc_cfg),
                mock.patch.object(sync_mcps, "CODEX_CFG", cx_cfg),
                mock.patch.object(sync_mcps, "load_ecosystem_mcps", return_value=fake_eco),
            ):
                ag_res = sync_mcps.sync_antigravity(core, wire_ecosystem=True, clean_dead=False, clean_orphans=False, dry_run=False)
                oc_res = sync_mcps.sync_opencode(core, clean_dead=False, dry_run=False, wire_ecosystem=True)
                cx_res = sync_mcps.sync_codex(core, dry_run=False, wire_ecosystem=True)

                self.assertIn("wired_ecosystem:rag-manager", ag_res["actions"])
                self.assertIn("wired_ecosystem:rag-manager", oc_res["actions"])
                self.assertIn("wired_ecosystem:rag-manager", cx_res["actions"])
                self.assertIn("rag-manager", json.loads(ag_cfg.read_text(encoding="utf-8"))["mcpServers"])
                self.assertIn("rag-manager", json.loads(oc_cfg.read_text(encoding="utf-8"))["mcp"])
                self.assertIn("[mcp_servers.rag-manager]", cx_cfg.read_text(encoding="utf-8"))

    def test_sync_harness_dispatcher_standard_json_and_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            std_cfg = base / ".custom" / "mcp.json"
            std_cfg.parent.mkdir(parents=True, exist_ok=True)
            fake_reg = {
                "customhost": {
                    "id": "customhost",
                    "name": "CustomHost",
                    "mcp": {"format": "standard_mcp_json", "config_path": std_cfg},
                },
                "nohost": {
                    "id": "nohost",
                    "name": "NoHost",
                    "mcp": {"format": "none", "config_path": None},
                },
            }
            core = {
                "serena": {"kind": "stdio", "command": "serena", "args": ["start-mcp-server"]},
                "context7": {"kind": "http", "url": "https://mcp.context7.com/mcp"},
            }
            res_std = sync_mcps.sync_harness("customhost", core, registry=fake_reg)
            res_none = sync_mcps.sync_harness("nohost", core, registry=fake_reg)

            self.assertEqual(res_none.get("skipped"), "mcp_unsupported")
            self.assertEqual(res_none.get("actions"), [])
            self.assertIn("synced:serena", res_std["actions"])
            self.assertIn("synced:context7", res_std["actions"])
            written = json.loads(std_cfg.read_text(encoding="utf-8"))
            self.assertEqual(written["mcpServers"]["serena"]["command"], "serena")
            self.assertEqual(written["mcpServers"]["context7"]["url"], "https://mcp.context7.com/mcp")


if __name__ == "__main__":
    unittest.main()
