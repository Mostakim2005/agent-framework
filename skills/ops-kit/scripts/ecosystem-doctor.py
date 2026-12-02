#!/usr/bin/env python3
"""Ecosystem-wide health dashboard reading %USERPROFILE%\\.local\\share\\ecosystem-registry.json.

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import shutil
import socket
import sys
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_REGISTRY = pathlib.Path.home() / ".local" / "share" / "ecosystem-registry.json"


def check_port(host: str, port: int, timeout: float = 1.0) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex((host, port)) == 0


def probe_http(url: str, timeout: float = 1.5) -> tuple[bool, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return (200 <= resp.status < 500, f"HTTP {resp.status}")
    except Exception as exc:
        return (False, str(exc))


def render_progress(idx: int, total: int, label: str) -> None:
    width = 20
    filled = int((idx / total) * width) if total else width
    bar = "#" * filled + "-" * (width - filled)
    pct = int((idx / total) * 100) if total else 100
    sys.stderr.write(f"\r[{bar}] {idx}/{total} ({pct}%) | {label[:32]:<32}")
    sys.stderr.flush()


def run_ecosystem_checks(reg_path: pathlib.Path) -> dict[str, Any]:
    if not reg_path.is_file():
        return {
            "status": "fail",
            "registry": str(reg_path),
            "error": f"Registry not found: {reg_path}",
            "services": [],
            "apps": [],
            "toolchains": [],
        }

    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    services = reg.get("services", {}) or {}
    apps = reg.get("apps", {}) or {}
    toolchains = reg.get("toolchains", {}) or {}

    total_items = len(services) + len(apps) + len(toolchains)
    step = 0

    svc_results: list[dict[str, Any]] = []
    for name, meta in sorted(services.items()):
        step += 1
        render_progress(step, total_items, f"service:{name}")
        url = (meta or {}).get("url") or (meta or {}).get("mcp") or ""
        health_url = (meta or {}).get("health") or (url.rstrip("/") + "/health" if url.startswith("http") else "")
        parsed = urllib.parse.urlparse(url) if url else None
        host = (parsed.hostname if parsed and parsed.hostname else "127.0.0.1")
        port = parsed.port if parsed and parsed.port else (meta or {}).get("port")
        port_open = check_port(host, int(port)) if port else False
        http_ok, http_detail = probe_http(health_url) if (port_open and health_url) else (False, "port closed" if port else "no URL")
        status = "up" if (http_ok or port_open) else "down"
        svc_results.append(
            {
                "name": name,
                "url": url,
                "port": port,
                "status": status,
                "detail": http_detail if port_open else "offline",
            }
        )

    app_results: list[dict[str, Any]] = []
    for name, meta in sorted(apps.items()):
        step += 1
        render_progress(step, total_items, f"app:{name}")
        meta = meta or {}
        paths = [meta.get(k) for k in ("executable", "cli", "repo", "vaultPath", "agentManagerRepo") if meta.get(k)]
        missing = [p for p in paths if not pathlib.Path(p).exists()]
        app_results.append(
            {
                "name": name,
                "status": "ok" if not missing else "warn",
                "checked_paths": len(paths),
                "missing_paths": missing,
            }
        )

    tc_results: list[dict[str, Any]] = []
    for name, val in sorted(toolchains.items()):
        step += 1
        render_progress(step, total_items, f"tool:{name}")
        path_str = val if isinstance(val, str) else (val or {}).get("path", "")
        exists = bool(path_str and (pathlib.Path(path_str).exists() or shutil.which(path_str)))
        tc_results.append({"name": name, "path": path_str, "status": "ok" if exists else "warn"})

    if total_items:
        sys.stderr.write("\n")

    any_warn = any(a["status"] != "ok" for a in app_results) or any(t["status"] != "ok" for t in tc_results)
    any_down = any(s["status"] == "down" for s in svc_results)
    overall = "degraded" if (any_warn or any_down) else "ok"

    return {
        "status": overall,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "registry": str(reg_path),
        "services": svc_results,
        "apps": app_results,
        "toolchains": tc_results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check all services, apps, and toolchains in ecosystem-registry.json.")
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY), help="Path to ecosystem-registry.json")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument("--report", action="store_true", help="Write Markdown report to Downloads")
    args = parser.parse_args()

    result = run_ecosystem_checks(pathlib.Path(args.registry))

    if args.report:
        dl = pathlib.Path.home() / "Downloads"
        dl.mkdir(parents=True, exist_ok=True)
        out_path = dl / "Ecosystem - Diagnostic Report.md"
        lines = [
            "# Ecosystem - Diagnostic Report",
            f"- **Status:** `{result['status']}`",
            f"- **Timestamp:** `{result.get('timestamp', '')}`",
            "",
            "## Services",
            "| Service | URL | Status | Detail |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for s in result["services"]:
            lines.append(f"| `{s['name']}` | `{s['url']}` | `{s['status'].upper()}` | {s['detail']} |")
        lines.extend(["", "## Apps & Toolchains"])
        for a in result["apps"]:
            lines.append(f"- App `{a['name']}`: `{a['status'].upper()}` (missing: {len(a['missing_paths'])})")
        for t in result["toolchains"]:
            lines.append(f"- Toolchain `{t['name']}`: `{t['status'].upper()}` (`{t['path']}`)")
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        if not args.json:
            print(f"Saved report: {out_path}")

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        if "error" in result:
            print(f"FAIL: {result['error']}")
            return 1
        print(f"Ecosystem Doctor: {result['status'].upper()}")
        print("Services:")
        for s in result["services"]:
            print(f"  [{s['status'].upper():4}] {s['name']:24} {s['url']} ({s['detail']})")
        print(f"Apps checked: {len(result['apps'])} | Toolchains checked: {len(result['toolchains'])}")

    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
