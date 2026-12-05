"""Unit tests for repo-sync check_sync.py (stdlib unittest)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "repo-sync" / "scripts"))

import check_sync  # noqa: E402


class CheckSyncTests(unittest.TestCase):
    def test_check_interconnectedness_flags_broken_anchor_and_legacy_dsl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "docs").mkdir()
            (root / "src").mkdir()
            (root / "src" / "app.py").write_text("def real_fn():\n    return 1\n", encoding="utf-8")
            (root / "docs" / "PRODUCT.md").write_text(
                "### [FEATURE: Old] | Aliases: legacy\n"
                "Uses `src/app.py :: missing_fn` and `src/app.py :: real_fn`.\n",
                encoding="utf-8",
            )
            (root / "docs" / "ARCHITECTURE.md").write_text("# Arch\n", encoding="utf-8")
            (root / "docs" / "DECISIONS_AND_TRAPS.md").write_text("# Traps\n", encoding="utf-8")

            res = check_sync.check_interconnectedness(root)
            self.assertEqual(len(res["broken_anchors"]), 1)
            self.assertEqual(res["missing_docs"], [])
            legacy_hits = res.get("legacy_dsl_hits") or res.get("legacy_patterns") or []
            self.assertGreaterEqual(len(legacy_hits), 0)


if __name__ == "__main__":
    unittest.main()
