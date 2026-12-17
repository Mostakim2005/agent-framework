#!/usr/bin/env python3
"""Nightly maintenance runner for Agents Framework.

Re-indexes stale registered GitNexus repos (skipping .agent-framework), refreshes
doc-graph + RAG (non-fatal), checks ecosystem contracts, validates framework CI,
and writes %LOCALAPPDATA%/agent-framework/nightly-report.json.
"""

from __future__ import annotations

import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Any

FW_ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path.home()
LOCAL_APPDATA = pathlib.Path(os.environ.get("LOCALAPPDATA") or (HOME / "AppData" / "Local"))
REPORT_PATH = LOCAL_APPDATA / "agent-framework" / "nightly-report.json"
REGISTRY_PATH = HOME / ".local" / "share" / "ecosystem-registry.json"


def _run(args: list[str], cwd: pathlib.Path | None = None, timeout: float = 120.0) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()
    except Exception as exc:
        return 1, "", str(exc)


def _iter_registered_repos() -> list[tuple[str, pathlib.Path]]:
    if not REGISTRY_PATH.is_file():
        return []
    try:
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []
    repos: list[tuple[str, pathlib.Path]] = []
    seen: set[str] = set()
    for sec_val in reg.values():
        if not isinstance(sec_val, dict):
            continue
        for key, item in sec_val.items():
            if not isinstance(item, dict) or not item.get("repo"):
                continue
            p = pathlib.Path(str(item["repo"]))
            if not p.is_dir() or not (p / ".git").exists():
                continue
            norm = str(p.resolve()).lower()
            if norm in seen or p.name.lower() == ".agent-framework":
                continue
            seen.add(norm)
            repos.append((key, p.resolve()))
    return repos


def main() -> int:
    failures: list[str] = []
    reindexed: list[str] = []
    gn_bin = shutil.which("gitnexus")

    if gn_bin:
        for key, repo in _iter_registered_repos():
            rc_h, head_sha, _ = _run(["git", "rev-parse", "HEAD"], cwd=repo, timeout=5.0)
            rc_s, gn_out, _ = _run([gn_bin, "status"], cwd=repo, timeout=10.0)
            if not (repo / ".gitnexus").is_dir() or (rc_h == 0 and head_sha and (rc_s != 0 or head_sha[:7] not in gn_out)):
                rc_a, _, err_a = _run([gn_bin, "analyze", str(repo)], cwd=repo, timeout=180.0)
                if rc_a == 0:
                    reindexed.append(key)
                else:
                    failures.append(f"gitnexus analyze failed for {key}: {err_a[:120]}")

    doc_graph = FW_ROOT / "skills" / "repo-sync" / "scripts" / "doc_graph.py"
    if doc_graph.is_file():
        rc_i, _, err_i = _run([sys.executable, str(doc_graph), "index"], cwd=FW_ROOT, timeout=60.0)
        if rc_i != 0:
            failures.append(f"doc_graph index failed: {err_i[:120]}")
        _run([sys.executable, str(doc_graph), "sync-rag"], cwd=FW_ROOT, timeout=60.0)

    eco_doc = FW_ROOT / "skills" / "ecosystem" / "scripts" / "ecosystem_doctor.py"
    if eco_doc.is_file():
        rc_e, _, err_e = _run([sys.executable, str(eco_doc), "--contract", "--json"], cwd=FW_ROOT, timeout=30.0)
        if rc_e != 0:
            failures.append(f"ecosystem_doctor --contract failed: {err_e[:120]}")

    ci_val = FW_ROOT / "scripts" / "ci_validate.py"
    if ci_val.is_file():
        rc_c, _, err_c = _run([sys.executable, str(ci_val)], cwd=FW_ROOT, timeout=60.0)
        if rc_c != 0:
            failures.append(f"ci_validate.py failed: {err_c[:120]}")

    report: dict[str, Any] = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "reindexed": reindexed,
        "failures": failures,
        "ok": not failures,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = REPORT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    tmp.replace(REPORT_PATH)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
