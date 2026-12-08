"""Unit tests for scripts/sync_skill_index.py (stdlib unittest)."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import sync_skill_index  # noqa: E402


class SyncSkillIndexTests(unittest.TestCase):
    def test_repo_skill_index_has_zero_drift(self) -> None:
        errors = sync_skill_index.check_parity(REPO_ROOT)
        self.assertEqual(errors, [])

    def test_plugin_gateway_routing_requires_sibling_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "sync-manifest.json").write_text(json.dumps({"packs": {}}), encoding="utf-8")
            (root / "AGENTS.md").write_text(
                "- `plugins/demo/skills/demo-core/SKILL.md` — Demo gateway.\n",
                encoding="utf-8",
            )
            p_dir = root / "plugins" / "demo"
            (p_dir / "skills" / "demo-core").mkdir(parents=True)
            (p_dir / "skills" / "demo-sub").mkdir(parents=True)
            (p_dir / "plugin.json").write_text(
                json.dumps({"name": "demo", "gatewaySkill": "demo-core"}),
                encoding="utf-8",
            )
            (p_dir / "skills" / "demo-core" / "SKILL.md").write_text(
                "---\nname: demo-core\ndescription: Demo gateway. Do NOT use outside tests.\n---\n# Core\nRoutes to demo-sub.\n",
                encoding="utf-8",
            )
            (p_dir / "skills" / "demo-sub" / "SKILL.md").write_text(
                "---\nname: demo-sub\ndescription: Demo sub-skill. Do NOT use outside tests.\n---\n# Sub\n",
                encoding="utf-8",
            )
            self.assertEqual(sync_skill_index.check_parity(root), [])

            # Removing sibling reference from gateway must fail parity
            (p_dir / "skills" / "demo-core" / "SKILL.md").write_text(
                "---\nname: demo-core\ndescription: Demo gateway. Do NOT use outside tests.\n---\n# Core\n",
                encoding="utf-8",
            )
            errs = sync_skill_index.check_parity(root)
            self.assertTrue(any("demo-sub" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
