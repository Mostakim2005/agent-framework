#!/usr/bin/env python3
"""Bidirectional multi-hop cross-repo doc & code-anchor impact graph + RAG Manager syncer.

Zero third-party dependencies (Python 3 standard library only).
Indexes AGENTS.md, docs/**/*.md, contracts/**/*.md, and initiatives/**/*.md across
all git repositories registered in ecosystem-registry.json and Agentic Harness.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import deque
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

_SERVER_MANAGER_DATA = (
    pathlib.Path(os.environ.get("LOCALAPPDATA", str(HOME / "AppData" / "Local")))
    / "ServerManager"
)
DEFAULT_GRAPH_PATH = _SERVER_MANAGER_DATA / "doc-graph.json"
DEFAULT_RAG_STATE_PATH = _SERVER_MANAGER_DATA / "doc-rag-state.json"
DEFAULT_CONFIG_PATH = _SERVER_MANAGER_DATA / "doc-graph-config.json"
DEFAULT_HOOK_LOG_PATH = _SERVER_MANAGER_DATA / "logs" / "doc-graph-hook.log"

DEFAULT_CONFIG: dict[str, Any] = {
    "wake_on_commit": True,
    "auto_rag_on_commit": True,
    "include_agentic_harness": True,
    "exclude_repos": [],
}

CODE_ANCHOR_RE = re.compile(
    r"`([^`\n]+?\.[A-Za-z0-9_+-]+)\s*::\s*([A-Za-z_][A-Za-z0-9_.:$]*)`"
    r"|`([^`\n]+?\.[A-Za-z0-9_+-]+)`\s*::\s*`([A-Za-z_][A-Za-z0-9_.:$]*)`"
)
CONTRACT_REF_RE = re.compile(r"`@contract\s*::\s*([^`\n]+)`")
CROSS_REPO_REF_RE = re.compile(
    r"`@([A-Za-z0-9_.-]+)/(docs/[^`\n]+|contracts/[^`\n]+|initiatives/[^`\n]+|AGENTS\.md)`"
)
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)\s#]+(?:\.md))(?:#[^)]*)?\)")
SCRIPT_REF_RE = re.compile(
    r"`(?:\.\\|\./)?((?:scripts|tools)/[A-Za-z0-9_.-]+\.(?:py|ps1|bat|cmd|sh)|[A-Za-z0-9_.-]+\.(?:bat|ps1))`"
)
HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
INTEGRATES_RE = re.compile(r"^\s*[-*]\s+\*\*Integrates With:\*\*\s*(.+)$", re.IGNORECASE)
PLACEHOLDER_PREFIXES = ("src/path/", "path/to/", "tests/feature.test.", "fileA", "fileB")
_SKIP_CONTAINER_DIRS = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "downloads",
        "external",
        "reference",
        "archive",
        "dist",
        "build",
        "__pycache__",
        ".ruff_cache",
        ".freebuff",
        ".gitnexus",
        ".serena",
        ".infigraph",
    }
)


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9_.-]+", "-", name.strip().lower()).strip("-")


def load_config(config_path: pathlib.Path | None = None) -> dict[str, Any]:
    """Load doc-graph-config.json merged with defaults and env overrides."""
    path = config_path or DEFAULT_CONFIG_PATH
    cfg = dict(DEFAULT_CONFIG)
    raw = read_json_safe(path, {})
    for key in DEFAULT_CONFIG:
        if key in raw:
            cfg[key] = raw[key]
    env_wake = os.environ.get("DOC_GRAPH_WAKE_RAG", "").strip().lower()
    if env_wake in ("1", "true", "on", "yes"):
        cfg["wake_on_commit"] = True
    elif env_wake in ("0", "false", "off", "no"):
        cfg["wake_on_commit"] = False
    return cfg


def save_config(cfg: dict[str, Any], config_path: pathlib.Path | None = None) -> pathlib.Path:
    path = config_path or DEFAULT_CONFIG_PATH
    merged = dict(DEFAULT_CONFIG)
    merged.update({k: v for k, v in cfg.items() if k in DEFAULT_CONFIG})
    write_json_atomic(path, merged)
    return path


def _is_repo_dir(path: pathlib.Path) -> bool:
    return (path / ".git").exists() or (
        (path / "AGENTS.md").is_file() and (path / "docs").is_dir()
    )


def discover_repos(
    registry_path: pathlib.Path | None = None,
    config_path: pathlib.Path | None = None,
) -> dict[str, pathlib.Path]:
    """Return {repo_slug: repo_path} across ecosystem-registry.json, Agentic Harness, and framework."""
    reg = read_json_safe(registry_path or REGISTRY_PATH, {})
    cfg = load_config(config_path)
    excludes = {_slugify(str(x)) for x in (cfg.get("exclude_repos") or []) if str(x).strip()}

    repos: dict[str, pathlib.Path] = {}
    seen_paths: set[pathlib.Path] = set()

    def add_repo(raw_path: pathlib.Path, preferred_slug: str | None = None) -> None:
        if not raw_path.is_dir():
            return
        resolved = raw_path.resolve()
        if resolved in seen_paths:
            return
        slug = preferred_slug or _slugify(resolved.name)
        if slug in excludes or _slugify(resolved.name) in excludes:
            return
        if slug in repos and repos[slug] != resolved:
            slug = _slugify(f"{resolved.parent.name}-{resolved.name}")
        repos[slug] = resolved
        seen_paths.add(resolved)

    fw_home = resolve_framework_home()
    if fw_home.is_dir():
        fw_slug = _slugify(fw_home.name.lstrip(".")) or "agent-framework"
        add_repo(fw_home, preferred_slug=fw_slug)

    for _key, val in (reg.get("apps") or {}).items():
        if not isinstance(val, dict):
            continue
        for field, raw in val.items():
            if not raw or not (field == "repo" or field.endswith("Repo")):
                continue
            add_repo(pathlib.Path(str(raw)))

    if cfg.get("include_agentic_harness", True):
        harness_raw = (reg.get("paths") or {}).get("agenticHarness")
        harness_dir = (
            pathlib.Path(str(harness_raw))
            if harness_raw
            else (HOME / "Documents" / "Agentic Harness")
        )
        if harness_dir.is_dir():
            for child in sorted(harness_dir.iterdir(), key=lambda p: p.name.lower()):
                if not child.is_dir() or child.name.lower() in _SKIP_CONTAINER_DIRS or child.name.startswith("."):
                    continue
                if _is_repo_dir(child):
                    add_repo(child)
                    continue
                # Inspect one container level (e.g. Obsidian Plugins/, Antigravity Plugins/)
                for sub in sorted(child.iterdir(), key=lambda p: p.name.lower()):
                    if not sub.is_dir() or sub.name.lower() in _SKIP_CONTAINER_DIRS or sub.name.startswith("."):
                        continue
                    if _is_repo_dir(sub):
                        add_repo(sub)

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


def _match_integrates_with(line: str, repo_slugs: set[str], current_slug: str) -> list[str]:
    m = INTEGRATES_RE.match(line)
    if not m or not repo_slugs:
        return []
    body = m.group(1).lower()
    matched: list[str] = []
    for slug in sorted(repo_slugs):
        if slug == current_slug:
            continue
        spaced = slug.replace("-", " ")
        compact = slug.replace("-", "")
        if (
            re.search(rf"(?<![a-z0-9]){re.escape(slug)}(?![a-z0-9])", body)
            or (spaced != slug and re.search(rf"(?<![a-z0-9]){re.escape(spaced)}(?![a-z0-9])", body))
            or (len(compact) >= 5 and re.search(rf"(?<![a-z0-9]){re.escape(compact)}(?![a-z0-9])", body))
        ):
            matched.append(slug)
    return matched


def parse_doc_references(
    repo_slug: str,
    repo_path: pathlib.Path,
    doc_path: pathlib.Path,
    repo_slugs: set[str] | None = None,
) -> dict[str, Any]:
    rel_doc = doc_path.relative_to(repo_path).as_posix()
    doc_id = f"{repo_slug}:{rel_doc}"
    text = doc_path.read_text(encoding="utf-8-sig", errors="replace")
    headings: list[str] = []
    code_anchors: list[str] = []
    contract_refs: list[str] = []
    cross_repo_refs: list[str] = []
    doc_links: list[str] = []
    script_refs: list[str] = []
    repo_links: list[str] = []
    locations: list[dict[str, Any]] = []

    known_slugs = repo_slugs or set()
    resolved_repo = repo_path.resolve()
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
            ref_key = f"{_slugify(m.group(1))}:{m.group(2).strip()}"
            cross_repo_refs.append(ref_key)
            locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": ref_key})

        if "ECOSYSTEM_INTEGRATION_CONTRACT" in line or "PC Manager/contracts/" in line:
            contract_refs.append("@contract::index")
            locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": "@contract::index"})

        for lm in MD_LINK_RE.finditer(line):
            raw_target = lm.group(1).strip()
            if raw_target.startswith(("http://", "https://", "mailto:", "file:")):
                continue
            cand = (doc_path.parent / raw_target).resolve()
            try:
                cand_rel = cand.relative_to(resolved_repo).as_posix()
            except ValueError:
                continue
            if cand.is_file() and cand_rel != rel_doc and not cand.name.upper().startswith("TEMP_"):
                target_id = f"{repo_slug}:{cand_rel}"
                doc_links.append(target_id)
                locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": target_id})

        for sm in SCRIPT_REF_RE.finditer(line):
            s_rel = sm.group(1).strip().replace("\\", "/")
            if (resolved_repo / s_rel).is_file():
                s_key = f"{repo_slug}:{s_rel}"
                script_refs.append(s_key)
                locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": s_key})

        if rel_doc == "AGENTS.md":
            for target_slug in _match_integrates_with(line, known_slugs, repo_slug):
                r_key = f"repo:{target_slug}"
                repo_links.append(r_key)
                locations.append({"doc_id": doc_id, "heading": current_heading, "line": line_no, "ref": r_key})

    return {
        "doc_id": doc_id,
        "repo": repo_slug,
        "rel_path": rel_doc,
        "abs_path": str(doc_path),
        "headings": headings[:40],
        "code_anchors": sorted(set(code_anchors)),
        "contract_refs": sorted(set(contract_refs)),
        "cross_repo_refs": sorted(set(cross_repo_refs)),
        "doc_links": sorted(set(doc_links)),
        "script_refs": sorted(set(script_refs)),
        "repo_links": sorted(set(repo_links)),
        "locations": locations,
    }


def _is_boundary_doc(rel_path: str) -> bool:
    return rel_path == "AGENTS.md" or rel_path.startswith(("contracts/", "initiatives/")) or rel_path == "docs/RUNBOOK.md"


def build_doc_graph(repos: dict[str, pathlib.Path]) -> dict[str, Any]:
    docs: dict[str, dict[str, Any]] = {}
    code_to_docs: dict[str, list[str]] = {}
    file_to_docs: dict[str, list[str]] = {}
    ref_to_docs: dict[str, list[str]] = {}
    ref_locations: dict[str, list[dict[str, Any]]] = {}
    doc_edges: dict[str, list[dict[str, str]]] = {}

    repo_slugs = set(repos.keys())

    def add_edge(src: str, dst: str, via: str, kind: str) -> None:
        if src == dst or src not in docs or dst not in docs:
            return
        lst = doc_edges.setdefault(src, [])
        entry = {"target": dst, "via": via, "kind": kind}
        if entry not in lst:
            lst.append(entry)

    for slug, rpath in sorted(repos.items()):
        for doc_path in iter_repo_docs(rpath):
            entry = parse_doc_references(slug, rpath, doc_path, repo_slugs=repo_slugs)
            doc_id = entry["doc_id"]
            docs[doc_id] = entry
            for anchor in entry["code_anchors"]:
                code_to_docs.setdefault(anchor, []).append(doc_id)
                file_part = anchor.split("::", 1)[0]
                file_to_docs.setdefault(file_part, []).append(doc_id)
            for sref in entry["script_refs"]:
                file_to_docs.setdefault(sref, []).append(doc_id)
            for ref in entry["contract_refs"] + entry["cross_repo_refs"] + entry["doc_links"] + entry["repo_links"]:
                ref_to_docs.setdefault(ref, []).append(doc_id)
            for loc in entry["locations"]:
                ref_locations.setdefault(loc["ref"], []).append(loc)
                if "::" in loc["ref"] and not loc["ref"].startswith("@contract::"):
                    fpart = loc["ref"].split("::", 1)[0]
                    ref_locations.setdefault(fpart, []).append(loc)

    # Build bidirectional doc <-> doc adjacency for transitive multi-hop traversal
    for doc_id, meta in docs.items():
        for target in meta.get("doc_links") or []:
            add_edge(doc_id, target, target, "doc_link")
            add_edge(target, doc_id, target, "doc_link")
        for target in meta.get("cross_repo_refs") or []:
            add_edge(doc_id, target, target, "cross_repo")
            add_edge(target, doc_id, target, "cross_repo")
        for rref in meta.get("repo_links") or []:
            target_slug = rref.split(":", 1)[1]
            target_agents = f"{target_slug}:AGENTS.md"
            if target_agents in docs:
                add_edge(doc_id, target_agents, rref, "integrates_with")
                add_edge(target_agents, doc_id, rref, "integrates_with")

    for rkey, dlist in ref_to_docs.items():
        if not rkey.startswith("@contract::") or rkey == "@contract::index":
            continue
        unique_docs = sorted(set(dlist))
        for i, src in enumerate(unique_docs):
            for dst in unique_docs[i + 1 :]:
                add_edge(src, dst, rkey, "contract")
                add_edge(dst, src, rkey, "contract")

    for mapping in (code_to_docs, file_to_docs, ref_to_docs):
        for k in mapping:
            mapping[k] = sorted(set(mapping[k]))

    return {
        "schema_version": 3,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repos": {k: str(v) for k, v in sorted(repos.items())},
        "stats": {
            "repo_count": len(repos),
            "doc_count": len(docs),
            "code_anchor_count": len(code_to_docs),
            "cross_ref_count": len(ref_to_docs),
            "edge_count": sum(len(v) for v in doc_edges.values()),
        },
        "docs": docs,
        "code_to_docs": code_to_docs,
        "file_to_docs": file_to_docs,
        "ref_to_docs": ref_to_docs,
        "ref_locations": ref_locations,
        "doc_edges": doc_edges,
    }


def _parse_trailing_json(text: str) -> dict[str, Any] | None:
    decoder = json.JSONDecoder()
    for idx in range(len(text)):
        if text[idx] != "{":
            continue
        try:
            obj, end = decoder.raw_decode(text, idx)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and ("impactedCount" in obj or "changedSymbols" in obj or "byDepth" in obj):
            if text[end:].strip().startswith(("(", "[")) or not text[end:].strip():
                return obj
    return None


def query_gitnexus_callers(
    repo_path: pathlib.Path,
    queries: list[str],
    timeout_s: float = 4.0,
) -> list[str]:
    """Query local .gitnexus/run.cjs (if indexed) to pull upstream caller files/symbols."""
    run_cjs = repo_path / ".gitnexus" / "run.cjs"
    if not run_cjs.is_file():
        return []

    extra_terms: list[str] = []
    seen: set[str] = set()

    def add_term(term: str) -> None:
        clean = term.strip().replace("\\", "/")
        if clean and clean not in seen:
            seen.add(clean)
            extra_terms.append(clean)

    # 1. If git working tree has changes, inspect changed symbols via detect-changes
    try:
        dc = subprocess.run(
            ["node", str(run_cjs), "detect-changes", "--scope", "all", "--repo", str(repo_path)],
            cwd=str(repo_path),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        dc_obj = _parse_trailing_json(dc.stdout or "")
        if dc_obj:
            for item in dc_obj.get("changedSymbols") or []:
                if isinstance(item, dict):
                    if item.get("filePath"):
                        add_term(str(item["filePath"]))
                    if item.get("name"):
                        add_term(str(item["name"]))
    except Exception:
        pass

    # 2. For bare symbol queries (e.g. BuildTrayMenuItems), expand 1-hop upstream callers
    for q in queries[:4]:
        if "/" in q or "\\" in q or ":" in q or "." in q or not re.match(r"^[A-Za-z_][A-Za-z0-9_]{2,}$", q):
            continue
        try:
            imp = subprocess.run(
                ["node", str(run_cjs), "impact", q, "--direction", "upstream", "--depth", "1", "--repo", str(repo_path)],
                cwd=str(repo_path),
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
            obj = _parse_trailing_json(imp.stdout or "")
            if not obj:
                continue
            by_depth = obj.get("byDepth") or {}
            if isinstance(by_depth, dict):
                for items in by_depth.values():
                    if not isinstance(items, list):
                        continue
                    for item in items:
                        if isinstance(item, dict):
                            if item.get("filePath"):
                                add_term(str(item["filePath"]))
                            if item.get("name"):
                                add_term(str(item["name"]))
        except Exception:
            continue

    return extra_terms


def query_impact(
    graph: dict[str, Any],
    queries: list[str],
    max_hops: int = 3,
    repo_path: pathlib.Path | None = None,
    use_gitnexus: bool = False,
) -> dict[str, Any]:
    affected_docs: set[str] = set()
    affected_code: set[str] = set()
    matched_refs: set[str] = set()
    hop_map: dict[str, int] = {}
    via_hops: list[dict[str, Any]] = []
    loc_seen: set[tuple[str, str, int, str]] = set()
    affected_locations: list[dict[str, Any]] = []

    def add_locs(items: list[dict[str, Any]], hop: int = 0) -> None:
        for loc in items:
            key = (loc["doc_id"], loc["heading"], int(loc["line"]), loc["ref"])
            if key not in loc_seen:
                loc_seen.add(key)
                affected_locations.append({**loc, "hop": hop})

    def seed_doc(doc_id: str) -> None:
        affected_docs.add(doc_id)
        if doc_id not in hop_map or hop_map[doc_id] > 0:
            hop_map[doc_id] = 0

    docs = graph.get("docs") or {}
    code_to_docs = graph.get("code_to_docs") or {}
    file_to_docs = graph.get("file_to_docs") or {}
    ref_to_docs = graph.get("ref_to_docs") or {}
    ref_locations = graph.get("ref_locations") or {}
    doc_edges = graph.get("doc_edges") or {}

    gitnexus_terms: list[str] = []
    if use_gitnexus and repo_path is not None:
        gitnexus_terms = query_gitnexus_callers(repo_path, queries)

    all_queries = list(queries)
    for t in gitnexus_terms:
        if t not in all_queries:
            all_queries.append(t)

    for raw_q in all_queries:
        q = raw_q.strip().replace("\\", "/")
        if not q:
            continue
        q_low = q.lower()

        # 1. Exact or suffix match against doc_id (doc -> code + reverse cross-refs)
        for doc_id, meta in docs.items():
            if q_low == doc_id.lower() or doc_id.lower().endswith("/" + q_low) or doc_id.lower().endswith(":" + q_low):
                seed_doc(doc_id)
                affected_code.update(meta.get("code_anchors") or [])
                matched_refs.update(meta.get("contract_refs") or [])
                matched_refs.update(meta.get("cross_repo_refs") or [])
                add_locs(meta.get("locations") or [], hop=0)
                for ref_key, ref_docs in ref_to_docs.items():
                    if q_low in ref_key.lower() or doc_id.lower() == ref_key.lower():
                        for rd in ref_docs:
                            seed_doc(rd)
                        matched_refs.add(ref_key)
                        add_locs(ref_locations.get(ref_key) or [], hop=0)

        # 2. Match against code_to_docs (code symbol -> docs)
        for anchor, dlist in code_to_docs.items():
            if q_low in anchor.lower():
                affected_code.add(anchor)
                for d in dlist:
                    seed_doc(d)
                add_locs(ref_locations.get(anchor) or [], hop=0)

        # 3. Match against file_to_docs (changed code/script file -> docs)
        for fkey, dlist in file_to_docs.items():
            if q_low in fkey.lower():
                for d in dlist:
                    seed_doc(d)
                add_locs(ref_locations.get(fkey) or [], hop=0)

        # 4. Match against contract / cross-repo / doc-link / repo-link refs
        for rkey, dlist in ref_to_docs.items():
            if q_low in rkey.lower():
                matched_refs.add(rkey)
                for d in dlist:
                    seed_doc(d)
                add_locs(ref_locations.get(rkey) or [], hop=0)

    # 5. Transitive multi-hop BFS over doc_edges (contract / cross_repo / doc_link / integrates_with)
    if max_hops > 0 and doc_edges:
        queue: deque[tuple[str, int]] = deque((d, 0) for d in sorted(affected_docs))
        while queue:
            cur_doc, depth = queue.popleft()
            if depth >= max_hops:
                continue
            cur_meta = docs.get(cur_doc) or {}
            cur_is_boundary = _is_boundary_doc(cur_meta.get("rel_path", ""))
            for edge in doc_edges.get(cur_doc) or []:
                nxt = edge["target"]
                kind = edge.get("kind", "")
                via = edge.get("via", "")
                if kind == "integrates_with" and (depth > 0 or not cur_is_boundary):
                    continue
                next_hop = depth + 1
                if nxt not in hop_map or next_hop < hop_map[nxt]:
                    hop_map[nxt] = next_hop
                    affected_docs.add(nxt)
                    matched_refs.add(via)
                    via_hops.append(
                        {"from": cur_doc, "to": nxt, "hop": next_hop, "kind": kind, "via": via}
                    )
                    nxt_meta = docs.get(nxt) or {}
                    nxt_locs = [
                        loc
                        for loc in (nxt_meta.get("locations") or [])
                        if loc.get("ref") == via or loc.get("ref") == cur_doc
                    ]
                    if nxt_locs:
                        add_locs(nxt_locs, hop=next_hop)
                    elif nxt_meta:
                        heading = (
                            f"# {nxt_meta['headings'][0]}"
                            if nxt_meta.get("headings")
                            else "(top)"
                        )
                        add_locs(
                            [{"doc_id": nxt, "heading": heading, "line": 1, "ref": f"hop{next_hop}:{via}"}],
                            hop=next_hop,
                        )
                    queue.append((nxt, next_hop))

    affected_locations.sort(key=lambda x: (int(x.get("hop", 0)), x["doc_id"], int(x["line"]), x["ref"]))
    return {
        "queries": queries,
        "gitnexus_expanded": gitnexus_terms,
        "affected_docs": sorted(affected_docs),
        "affected_code": sorted(affected_code),
        "matched_refs": sorted(matched_refs),
        "hop_map": {k: hop_map[k] for k in sorted(hop_map)},
        "via_hops": via_hops,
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


def _spawn_hidden(cmd: list[str], cwd: pathlib.Path | None = None) -> subprocess.Popen[bytes] | None:
    kwargs: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if cwd is not None and cwd.is_dir():
        kwargs["cwd"] = str(cwd)
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200
        )
    else:
        kwargs["start_new_session"] = True
    try:
        return subprocess.Popen(cmd, **kwargs)
    except OSError:
        return None


def _stop_temp_process(proc: subprocess.Popen[bytes] | None) -> None:
    if proc is None:
        return
    try:
        if proc.poll() is None:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True,
                    check=False,
                )
            else:
                proc.terminate()
                proc.wait(timeout=5)
    except Exception:
        pass


def _wake_rag_manager(base_url: str, reg: dict[str, Any]) -> tuple[bool, bool, subprocess.Popen[bytes] | None]:
    sm_proc = subprocess.run(
        ["server-manager", "start", "reg-ragmanager"],
        capture_output=True,
        text=True,
        check=False,
    )
    if sm_proc.returncode == 0:
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            if _probe_http_ok(f"{base_url}/health", timeout=2.0):
                return True, True, None
            time.sleep(0.5)
        return False, True, None

    # Fallback: launch rag-manager serve directly as a short-lived local process
    rag_repo_raw = ((reg.get("apps") or {}).get("ragManager") or {}).get("repo")
    rag_repo = pathlib.Path(str(rag_repo_raw)) if rag_repo_raw else None
    venv_exe = (rag_repo / ".venv" / "Scripts" / "rag-manager.exe") if rag_repo else None
    rag_bin = str(venv_exe) if (venv_exe and venv_exe.is_file()) else shutil.which("rag-manager")
    if not rag_bin:
        return False, False, None
    temp_proc = _spawn_hidden([rag_bin, "serve"], cwd=rag_repo)
    if temp_proc is None:
        return False, False, None
    deadline = time.monotonic() + 20.0
    while time.monotonic() < deadline:
        if _probe_http_ok(f"{base_url}/health", timeout=2.0):
            return True, False, temp_proc
        if temp_proc.poll() is not None:
            break
        time.sleep(0.5)
    _stop_temp_process(temp_proc)
    return False, False, None


def _wake_ollama(ollama_url: str) -> tuple[bool, subprocess.Popen[bytes] | None]:
    sm_proc = subprocess.run(
        ["server-manager", "start", "reg-ollama"],
        capture_output=True,
        text=True,
        check=False,
    )
    if sm_proc.returncode == 0:
        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline:
            if _probe_http_ok(f"{ollama_url}/api/tags", timeout=1.5):
                return True, None
            time.sleep(0.5)
        return True, None

    ollama_bin = shutil.which("ollama")
    if not ollama_bin and os.name == "nt":
        local_ollama = (
            pathlib.Path(os.environ.get("LOCALAPPDATA", str(HOME / "AppData" / "Local")))
            / "Programs"
            / "Ollama"
            / "ollama.exe"
        )
        if local_ollama.is_file():
            ollama_bin = str(local_ollama)
    if not ollama_bin:
        return False, None
    temp_proc = _spawn_hidden([ollama_bin, "serve"])
    if temp_proc is None:
        return False, None
    deadline = time.monotonic() + 15.0
    while time.monotonic() < deadline:
        if _probe_http_ok(f"{ollama_url}/api/tags", timeout=1.5):
            return False, temp_proc
        if temp_proc.poll() is not None:
            break
        time.sleep(0.5)
    return False, temp_proc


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
        content = p.read_text(encoding="utf-8-sig", errors="replace")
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

    started_rag_sm = False
    started_ollama_sm = False
    temp_rag_proc: subprocess.Popen[bytes] | None = None
    temp_ollama_proc: subprocess.Popen[bytes] | None = None
    rag_up = _probe_http_ok(f"{base_url}/health", timeout=2.0)
    if not rag_up and wake:
        rag_up, started_rag_sm, temp_rag_proc = _wake_rag_manager(base_url, reg)

    if not rag_up:
        if started_rag_sm:
            subprocess.run(["server-manager", "stop", "reg-ragmanager"], capture_output=True, text=True, check=False)
        _stop_temp_process(temp_rag_proc)
        return {
            "status": "rag_offline",
            "hint": "server-manager start reg-ragmanager (or rag-manager serve)",
            "doc_count": len(docs),
            "changed": len(pending),
            "skipped_unchanged": skipped_unchanged,
        }

    if wake and not _probe_http_ok(f"{ollama_url}/api/tags", timeout=1.5):
        started_ollama_sm, temp_ollama_proc = _wake_ollama(ollama_url)

    ingested = 0
    failed = 0
    failed_docs: list[str] = []
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        for meta, _content, digest in pending:
            src_app = _SOURCE_APP_MAP.get(str(meta.get("repo") or "").lower(), "obsidian")
            payload = json.dumps(
                {
                    "source_app": src_app,
                    "file_path": meta["abs_path"],
                    "xref_id": f"doc:{meta['doc_id']}",
                }
            ).encode("utf-8")
            ok_item = False
            for attempt in range(2):
                req = urllib.request.Request(
                    f"{base_url}/v1/ingest/event",
                    data=payload,
                    headers=headers,
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=90.0) as resp:
                        if 200 <= resp.status < 300:
                            ok_item = True
                            break
                except Exception:
                    if attempt == 0:
                        time.sleep(0.5)
            if ok_item:
                ingested += 1
                new_hashes[meta["doc_id"]] = digest
            else:
                failed += 1
                failed_docs.append(str(meta["doc_id"]))
    finally:
        if started_rag_sm:
            subprocess.run(["server-manager", "stop", "reg-ragmanager"], capture_output=True, text=True, check=False)
        _stop_temp_process(temp_rag_proc)
        if started_ollama_sm:
            subprocess.run(["server-manager", "stop", "reg-ollama"], capture_output=True, text=True, check=False)
        _stop_temp_process(temp_ollama_proc)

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
        "failed_docs": failed_docs,
        "woke_temporarily": bool(started_rag_sm or temp_rag_proc is not None),
    }


def query_rag_semantic_docs(
    queries: list[str],
    *,
    top_k: int = 6,
    timeout_s: float = 2.5,
) -> dict[str, Any]:
    """Query running RAG Manager (:27130) for doc:* artifacts matching changed files/symbols."""
    cleaned = [q.strip() for q in queries if isinstance(q, str) and q.strip()]
    if not cleaned:
        return {"status": "skipped", "hits": []}
    reg = read_json_safe(REGISTRY_PATH, {})
    sec = read_json_safe(SECRETS_PATH, {})
    rag_svc = (reg.get("services") or {}).get("ragManager") or {}
    base_url = str(rag_svc.get("url") or "http://127.0.0.1:27130").rstrip("/")
    if not _probe_http_ok(f"{base_url}/health", timeout=0.8):
        return {"status": "rag_offline", "hits": []}

    token = str((sec.get("tokens") or {}).get("ragManager") or "")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    query_text = " ".join(cleaned[:6])
    payload = json.dumps(
        {
            "query": query_text,
            "top_k": max(1, min(top_k * 2, 15)),
            "cluster": "general",
            "mode": "hybrid",
            "fts_only": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(f"{base_url}/v1/search", data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception as exc:
        return {"status": "error", "error": str(exc), "hits": []}

    seen: set[str] = set()
    hints: list[dict[str, Any]] = []
    for hit in data.get("hits") or []:
        xref_id = str(hit.get("xref_id") or "")
        if not xref_id.startswith("doc:"):
            continue
        doc_id = xref_id[4:]
        if doc_id in seen:
            continue
        seen.add(doc_id)
        hints.append(
            {
                "doc_id": doc_id,
                "domain": hit.get("domain"),
                "score": hit.get("score"),
                "snippet": str(hit.get("text_content") or hit.get("content") or "")[:180],
            }
        )
        if len(hints) >= top_k:
            break
    return {"status": "ok", "query": query_text, "hits": hints}


def _append_hook_log(line: str, log_path: pathlib.Path = DEFAULT_HOOK_LOG_PATH) -> None:
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        if log_path.is_file() and log_path.stat().st_size > 262144:
            tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-100:]
            log_path.write_text("\n".join(tail) + "\n", encoding="utf-8")
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        pass


def run_hook_sync(
    repo: pathlib.Path,
    graph_path: pathlib.Path = DEFAULT_GRAPH_PATH,
    state_path: pathlib.Path = DEFAULT_RAG_STATE_PATH,
    config_path: pathlib.Path = DEFAULT_CONFIG_PATH,
) -> dict[str, Any]:
    """Event-driven post-commit/post-merge index + optional RAG sync (zero polling)."""
    repos = discover_repos(config_path=config_path)
    resolved = repo.resolve()
    known_paths = {p.resolve() for p in repos.values()}
    if resolved not in known_paths:
        return {"status": "skipped_untracked_repo", "repo": str(resolved)}

    cfg = load_config(config_path)
    graph = build_doc_graph(repos)
    write_json_atomic(graph_path, graph)
    if not cfg.get("auto_rag_on_commit", True):
        rag_res = {"status": "disabled_by_config"}
    else:
        rag_res = sync_docs_to_rag(
            graph,
            state_path=state_path,
            wake=bool(cfg.get("wake_on_commit", True)),
        )
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _append_hook_log(
        f"[{stamp}] repo={resolved.name} docs={graph['stats']['doc_count']} "
        f"rag={rag_res.get('status')} ingested={rag_res.get('ingested', 0)} wake={cfg.get('wake_on_commit')}"
    )
    return {"status": "ok", "repo": str(resolved), "stats": graph["stats"], "rag_sync": rag_res}


def _render_hooks(script_path: pathlib.Path) -> dict[str, str]:
    posix_script = script_path.resolve().as_posix()
    py_resolver = (
        "PY=\"\"\n"
        "if command -v py >/dev/null 2>&1 && py -3 -c \"\" >/dev/null 2>&1; then\n"
        "  PY=\"py -3\"\n"
        "elif command -v python3 >/dev/null 2>&1 && python3 -c \"\" >/dev/null 2>&1; then\n"
        "  PY=\"python3\"\n"
        "elif command -v python >/dev/null 2>&1 && python -c \"\" >/dev/null 2>&1; then\n"
        "  PY=\"python\"\n"
        "fi\n"
    )
    pre_commit = (
        "#!/bin/sh\n"
        "# Global pre-commit hook: chain repo-local hook and run scripts/validate-repo.py (<0.2s).\n\n"
        "GIT_DIR=\"$(git rev-parse --git-dir 2>/dev/null)\"\n"
        "if [ -n \"$GIT_DIR\" ] && [ -x \"$GIT_DIR/hooks/pre-commit\" ]; then\n"
        "  \"$GIT_DIR/hooks/pre-commit\" \"$@\" || exit $?\n"
        "fi\n\n"
        "if [ \"${SKIP_REPO_VALIDATE:-0}\" = \"1\" ]; then\n"
        "  exit 0\n"
        "fi\n\n"
        "REPO_ROOT=\"$(git rev-parse --show-toplevel 2>/dev/null)\"\n"
        "if [ -n \"$REPO_ROOT\" ] && [ -f \"$REPO_ROOT/scripts/validate-repo.py\" ]; then\n"
        + py_resolver
        + "  if [ -n \"$PY\" ]; then\n"
        "    $PY \"$REPO_ROOT/scripts/validate-repo.py\" || exit $?\n"
        "  else\n"
        "    echo \"[WARN] pre-commit: no working Python 3 found; skipping validate-repo.py\" >&2\n"
        "  fi\n"
        "fi\n\n"
        "exit 0\n"
    )

    def _post_hook(hook_name: str, action: str) -> str:
        return (
            "#!/bin/sh\n"
            f"# Global {hook_name} hook: chain repo-local hook + detached GitNexus + detached doc_graph sync.\n\n"
            "GIT_DIR=\"$(git rev-parse --git-dir 2>/dev/null)\"\n"
            f"if [ -n \"$GIT_DIR\" ] && [ -x \"$GIT_DIR/hooks/{hook_name}\" ]; then\n"
            f"  \"$GIT_DIR/hooks/{hook_name}\" \"$@\" || exit $?\n"
            "fi\n\n"
            "REPO_ROOT=\"$(git rev-parse --show-toplevel 2>/dev/null)\"\n"
            "case \"$REPO_ROOT\" in\n"
            "  */Temp/*|*/tmp/*|/tmp/*) exit 0 ;;\n"
            "esac\n"
            "if [ -n \"$REPO_ROOT\" ]; then\n"
            "  if command -v gitnexus >/dev/null 2>&1; then\n"
            "    nohup gitnexus analyze \"$REPO_ROOT\" </dev/null >/dev/null 2>&1 &\n"
            "  fi\n"
            + py_resolver
            + f"  DG_SCRIPT=\"{posix_script}\"\n"
            "  if [ -n \"$PY\" ] && [ -f \"$DG_SCRIPT\" ]; then\n"
            "    nohup $PY \"$DG_SCRIPT\" hook-sync --repo \"$REPO_ROOT\" </dev/null >/dev/null 2>&1 &\n"
            "  fi\n"
            "fi\n\n"
            f"# {action} complete (non-blocking)\n"
            "exit 0\n"
        )

    return {
        "pre-commit": pre_commit,
        "post-commit": _post_hook("post-commit", "post-commit"),
        "post-merge": _post_hook("post-merge", "post-merge"),
    }


def manage_hooks(action: str, hooks_dir: pathlib.Path | None = None) -> dict[str, Any]:
    target_dir = hooks_dir or (HOME / ".git-hooks")
    script_path = pathlib.Path(__file__).resolve()
    if action == "status":
        cur_cfg = subprocess.run(
            ["git", "config", "--global", "--get", "core.hooksPath"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        files = {
            name: (target_dir / name).is_file()
            for name in ("pre-commit", "post-commit", "post-merge")
        }
        return {"hooks_dir": str(target_dir), "core_hooksPath": cur_cfg, "files": files}

    if action == "install":
        target_dir.mkdir(parents=True, exist_ok=True)
        for name, body in _render_hooks(script_path).items():
            (target_dir / name).write_text(body, encoding="utf-8", newline="\n")
        subprocess.run(
            ["git", "config", "--global", "core.hooksPath", target_dir.as_posix()],
            check=True,
            capture_output=True,
            text=True,
        )
        return {"status": "installed", "hooks_dir": str(target_dir), "doc_graph_script": str(script_path)}

    # uninstall doc-graph additions by restoring GitNexus-only post hooks and removing pre-commit if ours
    pre = target_dir / "pre-commit"
    if pre.is_file() and "scripts/validate-repo.py" in pre.read_text(encoding="utf-8", errors="ignore"):
        pre.unlink()
    for name in ("post-commit", "post-merge"):
        hp = target_dir / name
        if hp.is_file():
            kept = [
                ln for ln in hp.read_text(encoding="utf-8", errors="ignore").splitlines()
                if "doc_graph.py" not in ln and "DG_SCRIPT=" not in ln
            ]
            hp.write_text("\n".join(kept) + "\n", encoding="utf-8", newline="\n")
    return {"status": "uninstalled", "hooks_dir": str(target_dir)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Bidirectional multi-hop cross-repo doc & code-anchor impact graph.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="Build and save cross-repo doc-graph.json.")
    p_idx.add_argument("--out", default=str(DEFAULT_GRAPH_PATH))
    p_idx.add_argument("--json", action="store_true")

    p_imp = sub.add_parser("impact", help="Query multi-hop bidirectional doc/code impact with pinpoint heading + line locations.")
    p_imp.add_argument("queries", nargs="*", help="File path, symbol, doc_id, or @contract::Section")
    p_imp.add_argument("--git-diff", help="Inspect changed files from git diff HEAD in this repo path")
    p_imp.add_argument("--graph", default=str(DEFAULT_GRAPH_PATH))
    p_imp.add_argument("--max-hops", type=int, default=3, help="Max transitive hops over doc edges (default: 3)")
    p_imp.add_argument("--no-gitnexus", action="store_true", help="Disable optional .gitnexus caller expansion")
    p_imp.add_argument("--refresh", action="store_true", help="Rebuild doc-graph.json before querying")
    p_imp.add_argument("--json", action="store_true")

    p_rag = sub.add_parser("sync-rag", help="Incrementally sync changed repo docs into RAG Manager (codebase-docs).")
    p_rag.add_argument("--dry-run", action="store_true")
    p_rag.add_argument("--force", action="store_true", help="Re-ingest all docs ignoring saved SHA-256 state")
    p_rag.add_argument("--wake", action="store_true", help="Temporarily start RAG Manager (and Ollama if needed) and stop afterwards")
    p_rag.add_argument("--state", default=str(DEFAULT_RAG_STATE_PATH))
    p_rag.add_argument("--json", action="store_true")

    p_tog = sub.add_parser("rag-toggle", help="Quickly toggle or inspect automatic RAG Manager wake-on-commit.")
    p_tog.add_argument("mode", nargs="?", choices=["on", "off", "status"], default="status")
    p_tog.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    p_tog.add_argument("--json", action="store_true")

    p_cfg = sub.add_parser("config", help="Inspect or update doc-graph configuration.")
    p_cfg.add_argument("--wake-on-commit", choices=["on", "off"])
    p_cfg.add_argument("--auto-rag", choices=["on", "off"])
    p_cfg.add_argument("--include-harness", choices=["on", "off"])
    p_cfg.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    p_cfg.add_argument("--json", action="store_true")

    p_hk = sub.add_parser("hook-sync", help="Run non-blocking post-commit/post-merge doc-graph + RAG sync.")
    p_hk.add_argument("--repo", default=".")
    p_hk.add_argument("--graph", default=str(DEFAULT_GRAPH_PATH))
    p_hk.add_argument("--state", default=str(DEFAULT_RAG_STATE_PATH))
    p_hk.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    p_hk.add_argument("--json", action="store_true")

    p_hks = sub.add_parser("hooks", help="Install, inspect, or remove global git pre/post hooks.")
    p_hks.add_argument("action", choices=["install", "status", "uninstall"])
    p_hks.add_argument("--json", action="store_true")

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
                f"({st['code_anchor_count']} code anchors, {st['cross_ref_count']} cross-refs, "
                f"{st['edge_count']} edges) -> {out_path}"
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
        repo_ctx: pathlib.Path | None = None
        if args.git_diff:
            repo_ctx = pathlib.Path(args.git_diff).resolve()
            proc = subprocess.run(
                ["git", "-C", str(repo_ctx), "diff", "--name-only", "HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            queries.extend([ln.strip() for ln in proc.stdout.splitlines() if ln.strip()])
        res = query_impact(
            graph,
            queries,
            max_hops=max(0, args.max_hops),
            repo_path=repo_ctx,
            use_gitnexus=(not args.no_gitnexus and repo_ctx is not None),
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Queries: {', '.join(res['queries'])}")
            print(f"Pinpoint Doc Locations ({len(res['affected_locations'])}):")
            for loc in res["affected_locations"]:
                print(f"  - [hop {loc.get('hop', 0)}] {loc['doc_id']} :: {loc['heading']} (L{loc['line']})  [{loc['ref']}]")
            print(f"Affected Docs ({len(res['affected_docs'])}):")
            for d in res["affected_docs"]:
                print(f"  - {d} (hop {res['hop_map'].get(d, 0)})")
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

    if args.cmd == "rag-toggle":
        cpath = pathlib.Path(args.config)
        cfg = load_config(cpath)
        if args.mode in ("on", "off"):
            cfg["wake_on_commit"] = (args.mode == "on")
            save_config(cfg, cpath)
        out = {"config_path": str(cpath), **cfg}
        if args.json:
            print(json.dumps(out, indent=2))
        else:
            state = "ON" if cfg.get("wake_on_commit") else "OFF"
            print(f"RAG auto-wake on commit: {state} (auto_rag_on_commit={cfg.get('auto_rag_on_commit')}, config={cpath})")
        return 0

    if args.cmd == "config":
        cpath = pathlib.Path(args.config)
        cfg = load_config(cpath)
        changed = False
        if args.wake_on_commit:
            cfg["wake_on_commit"] = (args.wake_on_commit == "on")
            changed = True
        if args.auto_rag:
            cfg["auto_rag_on_commit"] = (args.auto_rag == "on")
            changed = True
        if args.include_harness:
            cfg["include_agentic_harness"] = (args.include_harness == "on")
            changed = True
        if changed:
            save_config(cfg, cpath)
        out = {"config_path": str(cpath), **cfg}
        print(json.dumps(out, indent=2) if args.json else f"Config ({cpath}): {cfg}")
        return 0

    if args.cmd == "hook-sync":
        res = run_hook_sync(
            pathlib.Path(args.repo),
            graph_path=pathlib.Path(args.graph),
            state_path=pathlib.Path(args.state),
            config_path=pathlib.Path(args.config),
        )
        if args.json:
            print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "hooks":
        res = manage_hooks(args.action)
        print(json.dumps(res, indent=2) if args.json else str(res))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
