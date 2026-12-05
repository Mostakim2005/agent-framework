"""Unit tests for scripts/sync_skill_index.py (stdlib unittest)."""

from __future__ import annotations

import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import sync_skill_index  # noqa: E402


class SyncSkillIndexTests(unittest.TestCase):
    def test_repo_skill_index_has_zero_drift(self) -> None:
        errors = sync_skill_index.check_parity(REPO_ROOT)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
