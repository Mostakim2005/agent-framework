#!/usr/bin/env python3
"""Bidirectional cross-repo document & code-anchor impact graph + RAG Manager syncer.

Zero third-party dependencies (Python 3 standard library only).
Indexes AGENTS.md, docs/**/*.md, contracts/**/*.md, and initiatives/**/*.md across
all git repositories registered in ecosystem-registry.json (plus Agents Framework).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Any

_ECO_SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "ecosystem" / "scripts"
if str(_ECO_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_ECO_SCRIPTS))

from ecosystem_common import (  # noqa: E402
    HOME,
    REGISTRY_PATH,
    SECRETS_PATH,
    read_json_safe,
    resolve_framework_home,
    write_json_atomic,
)

DEFAULT_GRAPH_PATH = (
    pathlib.Path(os.environ.get("LOCALAPPDATA", str(HOME / "AppData" / "Local")))
    / "ServerManager"
    / "doc-graph.json"
)
DEFAULT_RAG_STATE_PATH = (
    pathlib.Path(os.environ.get("LOCALAPPDATA", str(HOME / "AppData" / "Local")))
    / "ServerManager"
    / "doc-rag-state.json"
)

CODE_ANCHOR_RE = re.compile(
    r"`([^`\n]+?\.[A-Za-z0-9_+-]+)\s*::\s*([A-Za-z_][A-Za-z0-9_.:$]*)`"
    r"|`([^`\n]+?\.[A-Za-z0-9_+-]+)`\s*::\s*`([A-Za-z_][A-Za-z0-9_.:$]*)`"
)
CONTRACT_REF_RE = re.compile(r"`@contract\s*::\s*([^`\n]+)`")
CROSS_REPO_REF_RE = re.compile(r"`@([A-Za-z0-9_.-]+)/(docs/[^`\n]+|contracts/[^`\n]+|AGENTS\.md)`")
HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
PLACEHOLDER_PREFIXES = ("src/path/", "path/to/", "tests/feature.test.", "fileA", "fileB")


def discover_repos(registry_path: pathlib.Path | None = None) -> dict[str, pathlib.Path]:
    """Return {repo_slug: repo_path} from ecosystem-registry.json plus Agents Framework."""
    reg = read_json_safe(registry_path or REGISTRY_PATH, {})
    repos: dict[str, pathlib.Path] = {}
    fw_home = resolve_framework_home()
    if fw_home.is_dir():
        repos["agent-templates"] = fw_home.resolve()
    for key, val in (reg.get("apps") or {}).items():
        if not isinstance(val, dict):
            continue
        for field in ("repo", "agentManagerRepo"):
            raw = val.get(field)
            if not raw:
                continue
            p = pathlib.Path(raw)
            if p.is_dir():
                slug = p.name.lower().replace(" ", "-")
                repos[slug] = p.resolve()
    return repos


def iter_repo_docs(repo_path: pathlib.Path) -> list[pathlib.Path]:
    docs: list[pathlib.Path] = []
    agents = repo_path / "AGENTS.md"
    if agents.is_file():
        docs.append(agents)
    for sub in ("docs", "contracts", "initiatives"):
        sub_dir = repo_path / sub
        if sub_dir.is_dir():
            for md in sorted(sub_dir.rglob("*.md")):
                if md.name.upper().startswith("TEMP_"):
                    continue
                docs.append(md)
    return docs


def parse_doc_references(repo_slug: str, repo_path: pathlib.Path, doc_path: pathlib.Path) -> dict[str, Any]:
    rel_doc = doc_path.relative_to(repo_path).as_posix()
    doc_id = f"{repo_slug}:{rel_doc}"
    text = doc_path.read_text(encoding="utf-8-sig", errors="replace")
    headings: list[str] = []
    code_anchors: list[str] = []
    contract_refs: list[str] = []
    cross_repo_refs: list[str] = []
    locations: list[dict[str, Any]] = []

    current_heading = "(top)"
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        hm = HEADING_RE.match(line)
        if hm:
            current_heading = f"{hm.group(1)} {hm.group(2).strip()}"
            headings.append(hm.group(2).strip())
        for cm in CODE_ANCHOR_RE.finditer(line):
            f_path = (cm.group(1) or cm.group(3) or "").strip().replace("\\", "/")
            sym = (cm.group(2) or cm.group(4) or "").strip()
            if not f_path or f_path.startswith(PLACEHOLDER_PREFIXES) or any(ch in f_path for ch in "<>[]*%$"):
                continue
            ref_key = f"{repo_slug}:{f_path}::{sym}"
            code_anchors.append(ref_key)
            locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": ref_key})
        for m in CONTRACT_REF_RE.finditer(line):
            ref_key = f"@contract::{m.group(1).strip()}"
            contract_refs.append(ref_key)
            locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": ref_key})
        for m in CROSS_REPO_REF_RE.finditer(line):
            ref_key = f"{m.group(1).lower()}:{m.group(2).strip()}"
            cross_repo_refs.append(ref_key)
            locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": ref_key})
        if "ECOSYSTEM_INTEGRATION_CONTRACT" in line or "PC Manager/contracts/" in line:
            contract_refs.append("@contract::index")
            locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": "@contract::index"})

    return {
        "doc_id": doc_id,
        "repo": repo_slug,
        "rel_path": rel_doc,
        "abs_path": str(doc_path),
        "headings": headings[:40],
        "code_anchors": sorted(set(code_anchors)),
        "contract_refs": sorted(set(contract_refs)),
        "cross_repo_refs": sorted(set(cross_repo_refs)),
        "locations": locations,
    }


def build_doc_graph(repos: dict[str, pathlib.Path]) -> dict[str, Any]:
    docs: dict[str, dict[str, Any]] = {}
    code_to_docs: dict[str, list[str]] = {}
    file_to_docs: dict[str, list[str]] = {}
    ref_to_docs: dict[str, list[str]] = {}
    ref_locations: dict[str, list[dict[str, Any]]] = {}

    for slug, rpath in sorted(repos.items()):
        for doc_path in iter_repo_docs(rpath):
            entry = parse_doc_references(slug, rpath, doc_path)
            doc_id = entry["doc_id"]
            docs[doc_id] = entry
            for anchor in entry["code_anchors"]:
                code_to_docs.setdefault(anchor, []).append(doc_id)
                file_part = anchor.split("::", 1)[0]
                file_to_docs.setdefault(file_part, []).append(doc_id)
            for ref in entry["contract_refs"] + entry["cross_repo_refs"]:
                ref_to_docs.setdefault(ref, []).append(doc_id)
            for loc in entry["locations"]:
                ref_locations.setdefault(loc["ref"], []).append(loc)
                if "::" in loc["ref"] and not loc["ref"].startswith("@contract::"):
                    fpart = loc["ref"].split("::", 1)[0]
                    ref_locations.setdefault(fpart, []).append(loc)

    for mapping in (code_to_docs, file_to_docs, ref_to_docs):
        for k in mapping:
            mapping[k] = sorted(set(mapping[k]))

    return {
        "schema_version": 2,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repos": {k: str(v) for k, v in sorted(repos.items())},
        "stats": {
            "repo_count": len(repos),
            "doc_count": len(docs),
            "code_anchor_count": len(code_to_docs),
            "cross_ref_count": len(ref_to_docs),
        },
        "docs": docs,
        "code_to_docs": code_to_docs,
        "file_to_docs": file_to_docs,
        "ref_to_docs": ref_to_docs,
        "ref_locations": ref_locations,
    }


def query_impact(graph: dict[str, Any], queries: list[str]) -> dict[str, Any]:
    affected_docs: set[str] = set()
    affected_code: set[str] = set()
    matched_refs: set[str] = set()
    loc_seen: set[tuple[str, str, int, str]] = set()
    affected_locations: list[dict[str, Any]] = []

    def add_locs(items: list[dict[str, Any]]) -> None:
        for loc in items:
            key = (loc["doc_id"], loc["heading"], int(loc["line"]), loc["ref"])
            if key not in loc_seen:
                loc_seen.add(key)
                affected_locations.append(loc)

    docs = graph.get("docs") or {}
    code_to_docs = graph.get("code_to_docs") or {}
    file_to_docs = graph.get("file_to_docs") or {}
    ref_to_docs = graph.get("ref_to_docs") or {}
    ref_locations = graph.get("ref_locations") or {}

    for raw_q in queries:
        q = raw_q.strip().replace("\\", "/")
        if not q:
            continue
        q_low = q.lower()

        # 1. Exact or substring match against doc_id (doc -> code + reverse cross-refs)
        for doc_id, meta in docs.items():
            if q_low == doc_id.lower() or doc_id.lower().endswith("/" + q_low) or doc_id.lower().endswith(":" + q_low):
                affected_docs.add(doc_id)
                affected_code.update(meta.get("code_anchors") or [])
                matched_refs.update(meta.get("contract_refs") or [])
                matched_refs.update(meta.get("cross_repo_refs") or [])
                add_locs(meta.get("locations") or [])
                for ref_key, ref_docs in ref_to_docs.items():
                    if q_low in ref_key.lower() or doc_id.lower() == ref_key.lower():
                        affected_docs.update(ref_docs)
                        matched_refs.add(ref_key)
                        add_locs(ref_locations.get(ref_key) or [])

        # 2. Match against code_to_docs (code symbol -> docs)
        for anchor, dlist in code_to_docs.items():
            if q_low in anchor.lower():
                affected_code.add(anchor)
                affected_docs.update(dlist)
                add_locs(ref_locations.get(anchor) or [])

        # 3. Match against file_to_docs (changed code file -> docs)
        for fkey, dlist in file_to_docs.items():
            if q_low in fkey.lower():
                affected_docs.update(dlist)
                add_locs(ref_locations.get(fkey) or [])

        # 4. Match against contract / cross-repo refs
        for rkey, dlist in ref_to_docs.items():
            if q_low in rkey.lower():
                matched_refs.add(rkey)
                affected_docs.update(dlist)
                add_locs(ref_locations.get(rkey) or [])

    affected_locations.sort(key=lambda x: (x["doc_id"], int(x["line"]), x["ref"]))
    return {
        "queries": queries,
        "affected_docs": sorted(affected_docs),
        "affected_code": sorted(affected_code),
        "matched_refs": sorted(matched_refs),
        "affected_locations": affected_locations,
    }


_SOURCE_APP_MAP = {
    "deeptutor": "deeptutor",
    "mermaid-manager": "mermaid-manager",
    "gaussboard": "gaussboard",
    "obsidian-agent-manager": "obsidian",
    "anki-pentagram-bridge": "anki",
    "rag-manager": "books",
}


def _probe_http_ok(url: str, timeout: float = 2.0) -> bool:
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def sync_docs_to_rag(
    graph: dict[str, Any],
    dry_run: bool = False,
    state_path: pathlib.Path | None = None,
    force: bool = False,
    wake: bool = False,
) -> dict[str, Any]:
    reg = read_json_safe(REGISTRY_PATH, {})
    sec = read_json_safe(SECRETS_PATH, {})
    rag_svc = (reg.get("services") or {}).get("ragManager") or {}
    base_url = str(rag_svc.get("url") or "http://127.0.0.1:27130").rstrip("/")
    token = str((sec.get("tokens") or {}).get("ragManager") or "")
    ollama_url = str(((reg.get("services") or {}).get("ollama") or {}).get("url") or "http://127.0.0.1:11434").rstrip("/")

    st_file = state_path or DEFAULT_RAG_STATE_PATH
    prev_hashes: dict[str, str] = {} if force else (read_json_safe(st_file, {}).get("hashes") or {})
    new_hashes: dict[str, str] = dict(prev_hashes)

    docs = list((graph.get("docs") or {}).values())
    pending: list[tuple[dict[str, Any], str, str]] = []
    skipped_unchanged = 0
    for meta in docs:
        p = pathlib.Path(meta["abs_path"])
        if not p.is_file():
            continue
        content = p.read_text(encoding="utf-8-sig", errors="replace")[:32000]
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        if not force and prev_hashes.get(meta["doc_id"]) == digest:
            skipped_unchanged += 1
            continue
        pending.append((meta, content, digest))

    if dry_run:
        return {
            "status": "dry_run",
            "target": f"{base_url}/v1/ingest/event",
            "doc_count": len(docs),
            "changed": len(pending),
            "skipped_unchanged": skipped_unchanged,
            "ingested": 0,
            "failed": 0,
        }

    if not pending:
        return {
            "status": "ok",
            "doc_count": len(docs),
            "changed": 0,
            "skipped_unchanged": skipped_unchanged,
            "ingested": 0,
            "failed": 0,
        }

    started_rag = False
    started_ollama = False
    # Quick health check (with optional temporary wake)
    rag_up = _probe_http_ok(f"{base_url}/health", timeout=2.0)
    if not rag_up and wake:
        subprocess.run(["server-manager", "start", "reg-ragmanager"], capture_output=True, text=True, check=False)
        started_rag = True
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            if _probe_http_ok(f"{base_url}/health", timeout=2.0):
                rag_up = True
                break
            time.sleep(0.5)

    if not rag_up:
        if started_rag:
            subprocess.run(["server-manager", "stop", "reg-ragmanager"], capture_output=True, text=True, check=False)
        return {
            "status": "rag_offline",
            "hint": "server-manager start reg-ragmanager (or pass --wake)",
            "doc_count": len(docs),
            "changed": len(pending),
            "skipped_unchanged": skipped_unchanged,
        }

    if wake and not _probe_http_ok(f"{ollama_url}/api/tags", timeout=1.5):
        subprocess.run(["server-manager", "start", "reg-ollama"], capture_output=True, text=True, check=False)
        started_ollama = True
        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline:
            if _probe_http_ok(f"{ollama_url}/api/tags", timeout=1.5):
                break
            time.sleep(0.5)

    ingested = 0
    failed = 0
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        for meta, content, digest in pending:
            src_app = _SOURCE_APP_MAP.get(str(meta.get("repo") or "").lower(), "obsidian")
            payload = json.dumps(
                {
                    "source_app": src_app,
                    "file_path": meta["abs_path"],
                    "xref_id": f"doc:{meta['doc_id']}",
                }
            ).encode("utf-8")
            req = urllib.request.Request(f"{base_url}/v1/ingest/event", data=payload, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=20.0) as resp:
                    if 200 <= resp.status < 300:
                        ingested += 1
                        new_hashes[meta["doc_id"]] = digest
                    else:
                        failed += 1
            except Exception:
                failed += 1
    finally:
        if started_rag:
            subprocess.run(["server-manager", "stop", "reg-ragmanager"], capture_output=True, text=True, check=False)
        if started_ollama:
            subprocess.run(["server-manager", "stop", "reg-ollama"], capture_output=True, text=True, check=False)

    if ingested > 0:
        write_json_atomic(
            st_file,
            {
                "updated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "hashes": new_hashes,
            },
        )

    return {
        "status": "ok" if failed == 0 else "partial",
        "doc_count": len(docs),
        "changed": len(pending),
        "skipped_unchanged": skipped_unchanged,
        "ingested": ingested,
        "failed": failed,
        "woke_temporarily": started_rag,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Bidirectional cross-repo doc & code-anchor impact graph.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="Build and save cross-repo doc-graph.json.")
    p_idx.add_argument("--out", default=str(DEFAULT_GRAPH_PATH))
    p_idx.add_argument("--json", action="store_true")

    p_imp = sub.add_parser("impact", help="Query bidirectional doc/code impact with pinpoint heading + line locations.")
    p_imp.add_argument("queries", nargs="*", help="File path, symbol, doc_id, or @contract::Section")
    p_imp.add_argument("--git-diff", help="Inspect changed files from git diff HEAD in this repo path")
    p_imp.add_argument("--graph", default=str(DEFAULT_GRAPH_PATH))
    p_imp.add_argument("--refresh", action="store_true", help="Rebuild doc-graph.json before querying")
    p_imp.add_argument("--json", action="store_true")

    p_rag = sub.add_parser("sync-rag", help="Incrementally sync changed repo docs into RAG Manager (codebase-docs).")
    p_rag.add_argument("--dry-run", action="store_true")
    p_rag.add_argument("--force", action="store_true", help="Re-ingest all docs ignoring saved SHA-256 state")
    p_rag.add_argument("--wake", action="store_true", help="Temporarily start RAG Manager (and Ollama if needed) and stop afterwards")
    p_rag.add_argument("--state", default=str(DEFAULT_RAG_STATE_PATH))
    p_rag.add_argument("--json", action="store_true")

    args = parser.parse_args()

    if args.cmd == "index":
        graph = build_doc_graph(discover_repos())
        out_path = pathlib.Path(args.out)
        write_json_atomic(out_path, graph)
        if args.json:
            print(json.dumps({"out": str(out_path), **graph["stats"]}, indent=2))
        else:
            st = graph["stats"]
            print(
                f"Indexed {st['doc_count']} docs across {st['repo_count']} repos "
                f"({st['code_anchor_count']} code anchors, {st['cross_ref_count']} cross-refs) -> {out_path}"
            )
        return 0

    if args.cmd == "impact":
        gpath = pathlib.Path(args.graph)
        if args.refresh or not gpath.is_file():
            graph = build_doc_graph(discover_repos())
            write_json_atomic(gpath, graph)
        else:
            graph = read_json_safe(gpath)
        queries = list(args.queries)
        if args.git_diff:
            proc = subprocess.run(
                ["git", "-C", args.git_diff, "diff", "--name-only", "HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            queries.extend([ln.strip() for ln in proc.stdout.splitlines() if ln.strip()])
        res = query_impact(graph, queries)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Queries: {', '.join(res['queries'])}")
            print(f"Pinpoint Doc Locations ({len(res['affected_locations'])}):")
            for loc in res["affected_locations"]:
                print(f"  - {loc['doc_id']} :: {loc['heading']} (L{loc['line']})  [{loc['ref']}]")
            print(f"Affected Docs ({len(res['affected_docs'])}):")
            for d in res["affected_docs"]:
                print(f"  - {d}")
            print(f"Affected Code Anchors ({len(res['affected_code'])}):")
            for c in res["affected_code"]:
                print(f"  - {c}")
        return 0

    if args.cmd == "sync-rag":
        graph = build_doc_graph(discover_repos())
        res = sync_docs_to_rag(
            graph,
            dry_run=args.dry_run,
            state_path=pathlib.Path(args.state),
            force=args.force,
            wake=args.wake,
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(
                f"RAG Sync: {res['status']} (docs={res.get('doc_count', 0)}, "
                f"changed={res.get('changed', 0)}, skipped={res.get('skipped_unchanged', 0)}, "
                f"ingested={res.get('ingested', 0)})"
            )
        return 0 if res["status"] in ("ok", "dry_run", "rag_offline") else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
