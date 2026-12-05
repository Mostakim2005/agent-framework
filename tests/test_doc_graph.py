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


if __name__ == "__main__":
    unittest.main()
