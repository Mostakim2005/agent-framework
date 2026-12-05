#!/usr/bin/env python3
"""Agents Framework 6-stage coherence pipeline & health doctor (Python 3 stdlib only).

Runs deterministic checks across validation, skill-index parity, unit tests,
cross-repo doc_graph + incremental RAG sync, contract smoke test, and harness links.
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import subprocess
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent


def run_step(cmd: list[str], cwd: pathlib.Path = ROOT) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def run_doctor(fix: bool = False, wake_rag: bool = False) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    # 1. Framework hygiene, UTF-8, ASCII PS1, skill frontmatter & weight linter
    rc, out, err = run_step([sys.executable, "scripts/ci_validate.py"])
    checks.append({
        "stage": "ci_validate",
        "status": "pass" if rc == 0 else "fail",
        "detail": (out.splitlines()[-1] if out else err.splitlines()[0] if err else f"rc={rc}"),
    })

    # 2. Skill index parity (AGENTS.md Section 5 + sync-manifest.json)
    rc, out, err = run_step([sys.executable, "scripts/sync_skill_index.py", "--check"])
    checks.append({
        "stage": "skill_index",
        "status": "pass" if rc == 0 else "fail",
        "detail": (out.splitlines()[-1] if out else err.splitlines()[0] if err else f"rc={rc}"),
    })

    # 3. Centralized Python stdlib unit tests
    rc, out, err = run_step([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"])
    tail = (err or out).splitlines()
    checks.append({
        "stage": "unit_tests",
        "status": "pass" if rc == 0 else "fail",
        "detail": tail[-1] if tail else f"rc={rc}",
    })

    # 4. Cross-repo doc-graph index + hash-incremental RAG sync
    rc_idx, out_idx, err_idx = run_step([sys.executable, "skills/repo-sync/scripts/doc_graph.py", "index", "--json"])
    rag_cmd = [sys.executable, "skills/repo-sync/scripts/doc_graph.py", "sync-rag", "--json"]
    if wake_rag:
        rag_cmd.append("--wake")
    rc_rag, out_rag, _ = run_step(rag_cmd)
    idx_info = json.loads(out_idx) if (rc_idx == 0 and out_idx.startswith("{")) else {}
    rag_info = json.loads(out_rag) if (rc_rag == 0 and out_rag.startswith("{")) else {}
    rag_status = rag_info.get("status", "error")
    doc_status = "fail" if rc_idx != 0 else ("warn" if rag_status == "rag_offline" else ("pass" if rag_status == "ok" else "warn"))
    checks.append({
        "stage": "doc_graph_and_rag",
        "status": doc_status,
        "detail": (
            f"repos={idx_info.get('repo_count', '?')} docs={idx_info.get('doc_count', '?')} "
            f"anchors={idx_info.get('code_anchor_count', '?')} | rag={rag_status} "
            f"(ingested={rag_info.get('ingested', 0)}, skipped={rag_info.get('skipped_unchanged', 0)})"
        ),
    })

    # 5. Cross-repo contract & port-collision smoke check
    rc_c, out_c, err_c = run_step([sys.executable, "skills/ecosystem/scripts/ecosystem_doctor.py", "--contract", "--json"])
    c_info = json.loads(out_c) if (out_c.startswith("{")) else {}
    checks.append({
        "stage": "contract_smoke",
        "status": "pass" if rc_c == 0 else "fail",
        "detail": (
            f"modules={len(c_info.get('contract_modules', []))} "
            f"collisions={len(c_info.get('port_collisions', {}))} "
            f"initiatives={len(c_info.get('active_initiatives', []))}"
            if c_info else (err_c or f"rc={rc_c}")
        ),
    })

    # 6. Harness sync check (dry-run by default; real sync when --fix)
    ps_args = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "sync-all.ps1"), "-NoGitPush"]
    if not fix:
        ps_args.append("-DryRun")
    rc_s, out_s, err_s = run_step(ps_args)
    s_tail = (out_s or err_s).splitlines()
    checks.append({
        "stage": "harness_sync",
        "status": "pass" if rc_s == 0 else "fail",
        "detail": s_tail[-1] if s_tail else f"rc={rc_s}",
    })

    any_fail = any(c["status"] == "fail" for c in checks)
    any_warn = any(c["status"] == "warn" for c in checks)
    overall = "fail" if any_fail else ("degraded" if any_warn else "ok")
    return {
        "status": overall,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Agents Framework 6-stage coherence doctor.")
    parser.add_argument("--json", action="store_true", help="Emit deterministic JSON output")
    parser.add_argument("--fix", action="store_true", help="Run live harness sync instead of -DryRun")
    parser.add_argument("--wake-rag", action="store_true", help="Temporarily wake RAG Manager to ingest changed docs during check")
    args = parser.parse_args()

    result = run_doctor(fix=args.fix, wake_rag=args.wake_rag)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Agents Framework Doctor: {result['status'].upper()}")
        for c in result["checks"]:
            print(f"  [{c['status'].upper():4}] {c['stage']:18} {c['detail']}")
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
