#!/usr/bin/env python3
"""Lightweight CLI wrapper for the `llm` plugin -> delegates to Database Manager."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

DEFAULT_DB_MANAGER = Path.home() / "Documents" / "Agentic Harness" / "Database Manager"


def resolve_db_manager_root() -> Path:
    """Locate Database Manager repo via env var, ecosystem-registry.json, or default path."""
    env_dir = os.environ.get("DATABASE_MANAGER_DIR")
    if env_dir and Path(env_dir).is_dir():
        return Path(env_dir)

    reg_path = Path.home() / ".local" / "share" / "ecosystem-registry.json"
    if reg_path.is_file():
        try:
            reg = json.loads(reg_path.read_text(encoding="utf-8"))
            repo = ((reg.get("apps") or {}).get("databaseManager") or {}).get("repo")
            if repo and Path(repo).is_dir():
                return Path(repo)
        except Exception:
            pass

    if DEFAULT_DB_MANAGER.is_dir():
        return DEFAULT_DB_MANAGER
    raise FileNotFoundError("Database Manager repo not found. Set DATABASE_MANAGER_DIR.")


def _run_py(script: Path, args: list[str]) -> int:
    proc = subprocess.run([sys.executable, str(script), *args], cwd=script.parent.parent)
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="LLM Plugin CLI (powered by Database Manager)")
    sub = parser.add_subparsers(dest="command", required=True)

    q = sub.add_parser("query", help="Filter, sort, compare, and visualize LLM variants")
    q.add_argument("--models", help="Comma-separated model ID/name filters")
    q.add_argument("--provider", help="Comma-separated provider filters")
    q.add_argument("--effort", help="Comma-separated effort filters (low,medium,high,xhigh,max,default)")
    q.add_argument("--base", help="Baseline model[:effort] (default: gemini-4-hydrogen:medium)")
    q.add_argument("--sort", default="intel", choices=["intel", "cost", "time", "speed", "blended", "value", "ratio", "price_to_intel", "intel_pct", "cost_pct"])
    q.add_argument("--asc", action="store_true")
    q.add_argument("--min-intel", type=float)
    q.add_argument("--max-cost", type=float)
    q.add_argument("--pareto", action="store_true")
    q.add_argument("--concrete-only", action="store_true")
    q.add_argument("--free", action="store_true")
    q.add_argument("--open-weights", action="store_true")
    q.add_argument("--weights", help="Blended weights: in,out,cache_read,cache_write")
    q.add_argument("--limit", type=int, default=0)
    q.add_argument("--chart", choices=["pareto", "bar", "effort", "delta", "ratios", "tokens"])
    q.add_argument("--render-html", help="Custom output HTML path")
    q.add_argument("--json", action="store_true")

    r = sub.add_parser("refresh", help="Refresh live AI data in Database Manager")
    r.add_argument("--offline", action="store_true", help="Re-reconcile offline without network calls")

    u = sub.add_parser("upsert", help="Add or override a model / effort variant in Database Manager")
    u.add_argument("--id", required=True, help="Model ID (e.g. google/gemini-4-hydrogen or vendor/new-model)")
    u.add_argument("--name", help="Display name")
    u.add_argument("--provider", help="Provider name")
    u.add_argument("--effort", help="Effort tier (low, medium, high, xhigh, max, default)")
    u.add_argument("--intel", type=float, help="AA Intelligence Index")
    u.add_argument("--cost-task", type=float, help="Eval cost per task (USD)")
    u.add_argument("--time-task", type=float, help="Task time (seconds)")
    u.add_argument("--speed", type=float, help="Output speed (tok/s)")
    u.add_argument("--in", dest="price_in", type=float, help="Input price per 1M")
    u.add_argument("--out", dest="price_out", type=float, help="Output price per 1M")
    u.add_argument("--cache-read", type=float, help="Cache read price per 1M")
    u.add_argument("--cache-write", type=float, help="Cache write price per 1M")

    args = parser.parse_args()
    db_root = resolve_db_manager_root()

    if args.command == "query":
        fwd: list[str] = []
        for flag, val in (
            ("--models", args.models),
            ("--provider", args.provider),
            ("--effort", args.effort),
            ("--base", args.base),
            ("--sort", args.sort),
            ("--min-intel", args.min_intel),
            ("--max-cost", args.max_cost),
            ("--weights", args.weights),
            ("--limit", args.limit if args.limit else None),
            ("--chart", args.chart),
            ("--render-html", args.render_html),
        ):
            if val is not None:
                fwd.extend([flag, str(val)])
        for flag, on in (
            ("--asc", args.asc),
            ("--pareto", args.pareto),
            ("--concrete-only", args.concrete_only),
            ("--free", args.free),
            ("--open-weights", args.open_weights),
            ("--json", args.json),
        ):
            if on:
                fwd.append(flag)
        explorer = db_root / "src" / "ai_explorer.py"
        if explorer.is_file():
            return _run_py(explorer, fwd)
        # Fallback to running Database Manager HTTP API if repo files aren't local
        with urllib.request.urlopen("http://127.0.0.1:8770/api/ai/variants", timeout=10) as resp:
            print(resp.read().decode("utf-8"))
        return 0

    if args.command == "refresh":
        scraper = db_root / "src" / "scrapers" / "multi_site_ai.py"
        mode_flag = "--offline" if args.offline else "--live"
        return _run_py(scraper, [mode_flag, "--apply"])

    if args.command == "upsert":
        fwd = ["--upsert-id", args.id, "--apply-overrides"]
        for flag, val in (
            ("--set-name", args.name),
            ("--set-provider", args.provider),
            ("--set-effort", args.effort),
            ("--set-intel", args.intel),
            ("--set-cost-task", args.cost_task),
            ("--set-time-task", args.time_task),
            ("--set-speed", args.speed),
            ("--set-in", args.price_in),
            ("--set-out", args.price_out),
            ("--set-cache-read", args.cache_read),
            ("--set-cache-write", args.cache_write),
        ):
            if val is not None:
                fwd.extend([flag, str(val)])
        return _run_py(db_root / "src" / "ai_explorer.py", fwd)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
