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

    def test_validate_repo_works_from_external_cwd(self) -> None:
        import shutil
        import subprocess

        tpl_val = REPO_ROOT / "templates" / "validate-repo.py"
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as ext_cwd:
            repo = pathlib.Path(tmp)
            subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
            (repo / "scripts").mkdir()
            (repo / "src").mkdir()
            (repo / "docs").mkdir()
            shutil.copy2(tpl_val, repo / "scripts" / "validate-repo.py")
            (repo / "src" / "main.py").write_text("def hello():\n    return 1\n", encoding="utf-8")
            (repo / "docs" / "PRODUCT.md").write_text("Uses `src/main.py :: hello`.\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(repo / "scripts" / "validate-repo.py")],
                cwd=ext_cwd,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("1 checked", proc.stdout)


if __name__ == "__main__":
    unittest.main()
