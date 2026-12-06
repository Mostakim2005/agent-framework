"""Unit tests for bidirectional cross-repo doc_graph.py (stdlib unittest)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "repo-sync" / "scripts"))

import doc_graph  # noqa: E402


class DocGraphTests(unittest.TestCase):
    def test_bidirectional_code_doc_and_contract_impact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            repo_a = base / "rag-manager"
            repo_b = base / "deep-tutor"
            (repo_a / "docs").mkdir(parents=True)
            (repo_b / "docs").mkdir(parents=True)

            (repo_a / "docs" / "ARCHITECTURE.md").write_text(
                "# RAG Arch\nUses `src/search.py :: run_search` and `@contract :: RAG_Search_API`.\n",
                encoding="utf-8",
            )
            (repo_b / "docs" / "ARCHITECTURE.md").write_text(
                "# DeepTutor Arch\nCalls `@contract :: RAG_Search_API` and `@rag-manager/docs/ARCHITECTURE.md`.\n",
                encoding="utf-8",
            )

            graph = doc_graph.build_doc_graph({"rag-manager": repo_a, "deep-tutor": repo_b})
            self.assertEqual(graph["stats"]["doc_count"], 2)

            # Code -> Doc impact (including pinpoint heading + line number)
            code_imp = doc_graph.query_impact(graph, ["run_search"])
            self.assertIn("rag-manager:docs/ARCHITECTURE.md", code_imp["affected_docs"])
            self.assertTrue(
                any(
                    loc["doc_id"] == "rag-manager:docs/ARCHITECTURE.md"
                    and loc["heading"] == "# RAG Arch"
                    and loc["line"] == 2
                    for loc in code_imp["affected_locations"]
                )
            )

            # Doc -> Code impact
            doc_imp = doc_graph.query_impact(graph, ["rag-manager:docs/ARCHITECTURE.md"])
            self.assertIn("rag-manager:src/search.py::run_search", doc_imp["affected_code"])
            self.assertIn("deep-tutor:docs/ARCHITECTURE.md", doc_imp["affected_docs"])

            # Contract -> Cross-repo docs impact
            contract_imp = doc_graph.query_impact(graph, ["@contract::RAG_Search_API"])
            self.assertEqual(
                contract_imp["affected_docs"],
                ["deep-tutor:docs/ARCHITECTURE.md", "rag-manager:docs/ARCHITECTURE.md"],
            )

    def test_multi_hop_and_structural_edges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            repo_a = base / "alpha-app"
            repo_b = base / "beta-app"
            repo_c = base / "gamma-app"
            for r in (repo_a, repo_b, repo_c):
                (r / "docs").mkdir(parents=True)
            (repo_a / "src").mkdir()
            (repo_a / "src" / "core.py").write_text("def handle():\n    pass\n", encoding="utf-8")
            (repo_a / "docs" / "ARCHITECTURE.md").write_text(
                "# Alpha Arch\nUses `src/core.py :: handle`. See [overview](PRODUCT.md).\n",
                encoding="utf-8",
            )
            (repo_a / "docs" / "PRODUCT.md").write_text(
                "# Alpha Product\nFollows `@contract :: SharedAuth`.\n",
                encoding="utf-8",
            )
            (repo_b / "AGENTS.md").write_text(
                "# Beta\n* **Integrates With:** `Alpha App`, `Gamma App`\n",
                encoding="utf-8",
            )
            (repo_b / "docs" / "ARCHITECTURE.md").write_text(
                "# Beta Arch\nImplements `@contract :: SharedAuth`.\n",
                encoding="utf-8",
            )
            (repo_c / "AGENTS.md").write_text("# Gamma\n", encoding="utf-8")

            graph = doc_graph.build_doc_graph(
                {"alpha-app": repo_a, "beta-app": repo_b, "gamma-app": repo_c}
            )
            # handle -> alpha ARCHITECTURE (hop 0) -> alpha PRODUCT (hop 1) -> beta ARCHITECTURE (hop 2)
            imp = doc_graph.query_impact(graph, ["handle"], max_hops=3)
            self.assertEqual(imp["hop_map"].get("alpha-app:docs/ARCHITECTURE.md"), 0)
            self.assertEqual(imp["hop_map"].get("alpha-app:docs/PRODUCT.md"), 1)
            self.assertEqual(imp["hop_map"].get("beta-app:docs/ARCHITECTURE.md"), 2)

            # Querying boundary doc beta-app:AGENTS.md propagates across Integrates With to gamma-app:AGENTS.md
            ag_imp = doc_graph.query_impact(graph, ["beta-app:AGENTS.md"], max_hops=1)
            self.assertIn("gamma-app:AGENTS.md", ag_imp["affected_docs"])

    def test_discover_repos_includes_pentagram_bridge_and_harness(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            bridge = base / "Anki Pentagram Bridge"
            harness = base / "Agentic Harness"
            app1 = harness / "My Cool App"
            sub_container = harness / "Obsidian Plugins" / "My Plugin"
            for d in (bridge, app1, sub_container):
                (d / ".git").mkdir(parents=True)
            reg_path = base / "registry.json"
            reg_path.write_text(
                json.dumps(
                    {
                        "apps": {"anki": {"pentagramBridgeRepo": str(bridge)}},
                        "paths": {"agenticHarness": str(harness)},
                    }
                ),
                encoding="utf-8",
            )
            cfg_path = base / "cfg.json"
            doc_graph.save_config({"include_agentic_harness": True}, cfg_path)
            repos = doc_graph.discover_repos(registry_path=reg_path, config_path=cfg_path)
            self.assertIn("anki-pentagram-bridge", repos)
            self.assertIn("my-cool-app", repos)
            self.assertIn("my-plugin", repos)

    def test_rag_toggle_config_and_env_override(self) -> None:
        import os
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = pathlib.Path(tmp) / "doc-graph-config.json"
            doc_graph.save_config({"wake_on_commit": False, "auto_rag_on_commit": True}, cfg_path)
            self.assertFalse(doc_graph.load_config(cfg_path)["wake_on_commit"])
            with mock.patch.dict(os.environ, {"DOC_GRAPH_WAKE_RAG": "1"}):
                self.assertTrue(doc_graph.load_config(cfg_path)["wake_on_commit"])

    def test_sync_rag_incremental_skips_unchanged_docs(self) -> None:
        from unittest import mock

        class _FakeResp:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): return False

        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            repo = base / "sample-repo"
            (repo / "docs").mkdir(parents=True)
            doc = repo / "docs" / "PRODUCT.md"
            doc.write_text("# Product v1\n", encoding="utf-8")
            state_file = base / "doc-rag-state.json"

            graph = doc_graph.build_doc_graph({"sample-repo": repo})
            with mock.patch("urllib.request.urlopen", return_value=_FakeResp()):
                first = doc_graph.sync_docs_to_rag(graph, state_path=state_file)
                self.assertEqual(first["ingested"], 1)
                self.assertEqual(first["skipped_unchanged"], 0)

                second = doc_graph.sync_docs_to_rag(graph, state_path=state_file)
                self.assertEqual(second["ingested"], 0)
                self.assertEqual(second["skipped_unchanged"], 1)

                doc.write_text("# Product v2\n", encoding="utf-8")
                third = doc_graph.sync_docs_to_rag(graph, state_path=state_file)
                self.assertEqual(third["ingested"], 1)
                self.assertEqual(third["skipped_unchanged"], 0)


if __name__ == "__main__":
    unittest.main()
