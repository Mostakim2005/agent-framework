#!/usr/bin/env python3
"""Incremental post-change doc-impact, validation, doc-graph index, and RAG sync pipeline.

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from typing import Any

_REPO_SYNC_SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "repo-sync" / "scripts"
if str(_REPO_SYNC_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_REPO_SYNC_SCRIPTS))

import doc_graph  # noqa: E402
from ecosystem_common import write_json_atomic  # noqa: E402


_IGNORED_PREFIXES = (".claude/", ".infigraph/", ".serena/", ".gitnexus/", ".ci-logs/", ".ci-report/")
_IGNORED_FILES = frozenset({"CLAUDE.md"})


def collect_changed_files(repo: pathlib.Path, base_ref: str | None = None) -> list[str]:
    """Return changed/untracked relative paths in git repo (excluding harness noise)."""
    changed: list[str] = []
    if base_ref:
        diff_args = ["git", "-C", str(repo), "diff", "--name-only", f"{base_ref}..HEAD"]
        proc = subprocess.run(diff_args, capture_output=True, text=True, check=False)
        changed.extend(ln.strip() for ln in proc.stdout.splitlines() if ln.strip())

    proc_wt = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    for line in proc_wt.stdout.splitlines():
        if len(line) < 4:
            continue
        raw = line[3:].strip()
        if " -> " in raw:
            raw = raw.split(" -> ", 1)[1].strip()
        raw = raw.strip('"')
        if raw:
            changed.append(raw)

    # Deduplicate preserving order, filtering harness/cache noise
    seen: set[str] = set()
    unique: list[str] = []
    for item in changed:
        norm = item.replace("\\", "/")
        if norm in _IGNORED_FILES or norm.startswith(_IGNORED_PREFIXES):
            continue
        if norm not in seen:
            seen.add(norm)
            unique.append(norm)
    return unique


def find_ephemeral_docs(repo: pathlib.Path) -> list[str]:
    """Flag disposable TEMP_*.md and HANDOVER.md files inside repo root or docs/."""
    found: list[str] = []
    for candidate in list(repo.glob("TEMP_*.md")) + list((repo / "docs").glob("TEMP_*.md")):
        if candidate.is_file():
            found.append(candidate.relative_to(repo).as_posix())
    handover = repo / "HANDOVER.md"
    if handover.is_file():
        found.append("HANDOVER.md")
    return sorted(set(found))


def run_validate_repo(repo: pathlib.Path) -> dict[str, Any]:
    """Run repo's scripts/validate-repo.py when present."""
    validator = repo / "scripts" / "validate-repo.py"
    if not validator.is_file():
        return {"ran": False, "ok": True, "reason": "scripts/validate-repo.py not present"}
    proc = subprocess.run(
        [sys.executable, str(validator)],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "ran": True,
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def run_pre_phase(
    repo: pathlib.Path,
    queries: list[str],
    base_ref: str | None,
    graph_path: pathlib.Path,
    refresh: bool,
    max_hops: int = 3,
    use_gitnexus: bool = True,
) -> dict[str, Any]:
    changed = collect_changed_files(repo, base_ref=base_ref)
    all_queries = list(queries) + changed
    if refresh or not graph_path.is_file():
        graph = doc_graph.build_doc_graph(doc_graph.discover_repos())
        write_json_atomic(graph_path, graph)
    else:
        graph = doc_graph.read_json_safe(graph_path, {})
    impact = (
        doc_graph.query_impact(
            graph,
            all_queries,
            max_hops=max_hops,
            repo_path=repo,
            use_gitnexus=use_gitnexus,
        )
        if all_queries
        else {
            "queries": [],
            "affected_docs": [],
            "affected_locations": [],
            "affected_code": [],
        }
    )
    ephemeral = find_ephemeral_docs(repo)
    semantic_docs = doc_graph.query_rag_semantic_docs(all_queries)
    return {
        "changed_files": changed,
        "ephemeral_files": ephemeral,
        "impact": impact,
        "semantic_doc_hints": semantic_docs,
    }


def run_post_phase(
    repo: pathlib.Path,
    graph_path: pathlib.Path,
    state_path: pathlib.Path,
    wake: bool,
    dry_run: bool,
    skip_rag: bool,
) -> dict[str, Any]:
    validation = run_validate_repo(repo)
    graph = doc_graph.build_doc_graph(doc_graph.discover_repos())
    if not dry_run:
        write_json_atomic(graph_path, graph)
    rag_result: dict[str, Any]
    if skip_rag:
        rag_result = {"status": "skipped"}
    else:
        rag_result = doc_graph.sync_docs_to_rag(
            graph,
            dry_run=dry_run,
            state_path=state_path,
            wake=wake,
        )
    return {
        "validation": validation,
        "graph_stats": graph.get("stats", {}),
        "graph_path": str(graph_path),
        "rag_sync": rag_result,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run incremental doc-impact check, validation, doc-graph index, and RAG sync."
    )
    parser.add_argument("--repo", default=".", help="Target repository path (default: .)")
    parser.add_argument(
        "--phase",
        choices=["pre", "post", "all"],
        default="all",
        help="Run pre-edit impact check, post-edit index/RAG sync, or both",
    )
    parser.add_argument("--base", help="Optional git base ref (e.g. HEAD~1) for committed diff impact")
    parser.add_argument("--query", action="append", default=[], help="Extra symbol/file query for impact")
    parser.add_argument("--graph", default=str(doc_graph.DEFAULT_GRAPH_PATH))
    parser.add_argument("--state", default=str(doc_graph.DEFAULT_RAG_STATE_PATH))
    parser.add_argument("--refresh", action="store_true", help="Rebuild doc-graph.json before pre impact")
    parser.add_argument("--max-hops", type=int, default=3, help="Max transitive hops in doc-graph (default: 3)")
    parser.add_argument("--no-gitnexus", action="store_true", help="Disable .gitnexus caller expansion")
    parser.add_argument("--wake", action="store_true", help="Temporarily wake RAG Manager / Ollama for sync")
    parser.add_argument(
        "--no-wake",
        action="store_true",
        help="Disable automatic RAG Manager wake during post phase",
    )
    parser.add_argument("--auto-wake", action="store_true", help="Read wake_on_commit toggle from doc-graph-config.json")
    parser.add_argument("--skip-rag", action="store_true", help="Skip RAG Manager sync in post phase")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    repo = pathlib.Path(args.repo).resolve()
    graph_path = pathlib.Path(args.graph)
    state_path = pathlib.Path(args.state)
    result: dict[str, Any] = {"repo": str(repo), "phase": args.phase}

    ok = True
    if args.phase in ("pre", "all"):
        result["pre"] = run_pre_phase(
            repo,
            args.query,
            args.base,
            graph_path,
            args.refresh,
            max_hops=max(0, args.max_hops),
            use_gitnexus=(not args.no_gitnexus),
        )
    if args.phase in ("post", "all"):
        if args.no_wake:
            effective_wake = False
        elif args.wake:
            effective_wake = True
        else:
            effective_wake = bool(doc_graph.load_config().get("wake_on_commit", True))
        post = run_post_phase(repo, graph_path, state_path, effective_wake, args.dry_run, args.skip_rag)
        result["post"] = post
        if not post["validation"]["ok"]:
            ok = False
        if post["rag_sync"].get("failed", 0) > 0:
            ok = False

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        if "pre" in result:
            pre = result["pre"]
            print(f"Changed files ({len(pre['changed_files'])}): {', '.join(pre['changed_files']) or 'none'}")
            if pre["ephemeral_files"]:
                print(f"[WARN] Ephemeral files to fold/delete: {', '.join(pre['ephemeral_files'])}")
            locs = pre["impact"].get("affected_locations", [])
            print(f"Pinpoint doc locations ({len(locs)}):")
            for loc in locs:
                print(f"  - {loc['doc_id']} :: {loc['heading']} (L{loc['line']})  [{loc['ref']}]")
        if "post" in result:
            post = result["post"]
            v = post["validation"]
            print(f"validate-repo.py: {'OK' if v['ok'] else 'FAILED'} (ran={v['ran']})")
            st = post["graph_stats"]
            print(f"doc-graph: {st.get('doc_count', 0)} docs across {st.get('repo_count', 0)} repos -> {post['graph_path']}")
            rs = post["rag_sync"]
            print(f"RAG sync: {rs.get('status')} (changed={rs.get('changed', 0)}, ingested={rs.get('ingested', 0)})")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
