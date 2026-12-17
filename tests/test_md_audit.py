"""Unit tests for modularized md_audit package and CLI shim (stdlib unittest)."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "plugins" / "obsidian-suite" / "skills" / "markdown-organizer" / "scripts"))

import md_audit  # noqa: E402


class MdAuditTests(unittest.TestCase):
    def test_analyze_markdown_detects_duplicate_headings_and_urls(self) -> None:
        sample = (
            "# Title\n\n"
            "## Setup\nSee https://example.com/docs for details.\n\n"
            "## Setup\nAgain see https://example.com/docs here.\n"
        )
        res = md_audit.analyze_markdown(sample)
        self.assertGreaterEqual(len(res["duplicates"]["repeated_headings"]), 1)
        self.assertGreaterEqual(len(res["duplicates"]["repeated_urls"]), 1)

    def test_verify_lossless_passes_when_preserved_and_fails_on_drop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            orig = base / "note.md.bak"
            good = base / "note.md"
            bad = base / "note_bad.md"

            orig.write_text("# Doc\n\n## Alpha\n- https://example.com/a\n- `code_token`\n", encoding="utf-8")
            good.write_text("# Doc\n\n## Alpha\n- https://example.com/a\n- `code_token`\n", encoding="utf-8")
            bad.write_text("# Doc\n\n## Alpha\n- `code_token`\n", encoding="utf-8")

            ok_res = md_audit.verify_lossless(orig, good, False, False, "auto", None)
            self.assertTrue(ok_res["passed"])

            fail_res = md_audit.verify_lossless(orig, bad, False, False, "auto", None)
            self.assertFalse(fail_res["passed"])
            self.assertIn("missing_urls", fail_res["failure_categories"])

    def test_cli_shim_help_exits_zero(self) -> None:
        shim = REPO_ROOT / "plugins" / "obsidian-suite" / "skills" / "markdown-organizer" / "scripts" / "md_audit.py"
        proc = subprocess.run([sys.executable, str(shim), "--help"], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("ensure-obsidian", proc.stdout)


if __name__ == "__main__":
    unittest.main()
