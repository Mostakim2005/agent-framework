"""Unit tests for ci_validate.find_duplicate_directives."""

from __future__ import annotations

import importlib.util
import pathlib
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load_ci_validate():
    spec = importlib.util.spec_from_file_location(
        "ci_validate_mod", str(REPO_ROOT / "scripts" / "ci_validate.py")
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestDuplicateDirectives(unittest.TestCase):
    def test_detects_duplicate_and_ignores_fenced_code(self) -> None:
        mod = _load_ci_validate()
        shared = (
            "Always verify that every public contract change is reflected in the downstream "
            "integration guide before merging any pull request."
        )
        fenced_shared = (
            "This long line inside a fenced code block is intentionally repeated across two "
            "files and should be ignored by the duplicate directive detector."
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "AGENTS.md").write_text(
                f"# Global\n\n- Unique line in agents file that is long enough to be tracked by the detector without colliding.\n\n```\n{fenced_shared}\n```\n",
                encoding="utf-8",
            )
            (root / "skills" / "a").mkdir(parents=True)
            (root / "skills" / "b").mkdir(parents=True)
            (root / "skills" / "a" / "SKILL.md").write_text(
                f"---\nname: a\n---\n\n- {shared}\n\n```text\n{fenced_shared}\n```\n",
                encoding="utf-8",
            )
            (root / "skills" / "b" / "SKILL.md").write_text(
                f"---\nname: b\n---\n\n1. **{shared}**\n",
                encoding="utf-8",
            )

            warnings = mod.find_duplicate_directives(root)
            self.assertEqual(len(warnings), 1)
            self.assertIn("skills/a/SKILL.md", warnings[0])
            self.assertIn("skills/b/SKILL.md", warnings[0])


if __name__ == "__main__":
    unittest.main()
