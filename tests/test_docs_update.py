"""Unit tests for skills/repo-sync/scripts/docs_update.py and its backward-compat shim."""

from __future__ import annotations

import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "repo-sync" / "scripts"))

import doc_graph  # noqa: E402
import docs_update  # noqa: E402


class DocsUpdateTests(unittest.TestCase):
    def test_pre_phase_detects_ephemeral_docs_and_impact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Tester"], cwd=root, check=True)

            (root / "src").mkdir()
            (root / "docs").mkdir()
            (root / "src" / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
            (root / "docs" / "ARCHITECTURE.md").write_text(
                "## Core\nUses `src/app.py :: run`.\n", encoding="utf-8"
            )
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(
                ["git", "-c", "core.hooksPath=", "commit", "-m", "init"],
                cwd=root,
                check=True,
                capture_output=True,
            )

            (root / "src" / "app.py").write_text("def run():\n    return 2\n", encoding="utf-8")
            (root / "TEMP_NOTES_test.md").write_text("scratch\n", encoding="utf-8")
            (root / "CLAUDE.md").write_text("noise\n", encoding="utf-8")
            (root / ".claude").mkdir()
            (root / ".claude" / "settings.json").write_text("{}", encoding="utf-8")

            graph = doc_graph.build_doc_graph({"demo": root})
            graph_file = root / "doc-graph.json"
            doc_graph.write_json_atomic(graph_file, graph)

            res = docs_update.run_pre_phase(root, [], None, graph_file, refresh=False)
            self.assertIn("src/app.py", res["changed_files"])
            self.assertNotIn("CLAUDE.md", res["changed_files"])
            self.assertNotIn(".claude/", res["changed_files"])
            self.assertEqual(res["ephemeral_files"], ["TEMP_NOTES_test.md"])
            self.assertIn("demo:docs/ARCHITECTURE.md", res["impact"]["affected_docs"])

    def test_post_phase_runs_validator_and_refreshes_graph(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "scripts").mkdir()
            (root / "scripts" / "validate-repo.py").write_text("print('ok')\n", encoding="utf-8")
            graph_file = root / "doc-graph.json"
            state_file = root / "rag-state.json"

            res = docs_update.run_post_phase(
                root,
                graph_file,
                state_file,
                wake=False,
                dry_run=False,
                skip_rag=True,
            )
            self.assertTrue(res["validation"]["ran"])
            self.assertTrue(res["validation"]["ok"])
            self.assertEqual(res["rag_sync"]["status"], "skipped")
            self.assertTrue(graph_file.is_file())

    def test_legacy_docs_update_shim_exposes_canonical_api(self) -> None:
        shim_path = REPO_ROOT / "skills" / "docs-update" / "scripts" / "docs_update.py"
        self.assertTrue(shim_path.is_file())
        spec = importlib.util.spec_from_file_location("_test_legacy_docs_update_shim", str(shim_path))
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for attr in ("run_pre_phase", "run_post_phase", "main"):
            self.assertTrue(callable(getattr(mod, attr, None)), f"shim missing {attr}")


if __name__ == "__main__":
    unittest.main()
