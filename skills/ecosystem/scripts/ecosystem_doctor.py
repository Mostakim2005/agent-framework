#!/usr/bin/env python3
"""Ecosystem-wide health dashboard reading %USERPROFILE%\\.local\\share\\ecosystem-registry.json.

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ecosystem_common import (  # noqa: E402
    ensure_obsidian_running,
    read_json_safe as _read_json_safe,
    resolve_harness_mcp_paths,
)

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


def probe_mcp_http(url: str, headers: dict[str, str] | None = None, timeout: float = 2.0) -> tuple[str, str]:
    req = urllib.request.Request(
        url,
        method="POST",
        data=b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"ecosystem-doctor","version":"1.0"}}}',
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            **(headers or {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return ("ok", f"HTTP {resp.status}")
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            return ("warn", "HTTP 401 Unauthorized (auth/token required)")
        if exc.code in (400, 405, 406):
            return ("ok", f"Reachable (HTTP {exc.code})")
        return ("warn", f"HTTP {exc.code}")
    except Exception as exc:
        parsed = urllib.parse.urlparse(url)
        if parsed.hostname in ("127.0.0.1", "localhost"):
            return ("warn", "Local MCP service offline")
        return ("warn", str(exc)[:80])


def check_command_exists(cmd: str | list[str] | None) -> bool:
    if not cmd:
        return False
    exe = cmd[0] if isinstance(cmd, list) else cmd
    p = pathlib.Path(exe)
    if p.is_absolute() or "\\" in exe or "/" in exe:
        return p.is_file()
    return shutil.which(exe) is not None


def check_gitnexus_repos() -> dict[str, Any]:
    gn = shutil.which("gitnexus") or str(pathlib.Path.home() / "AppData" / "Roaming" / "npm" / "gitnexus.cmd")
    if not pathlib.Path(gn).is_file() and not shutil.which("gitnexus"):
        return {"installed": False, "indexed_count": 0, "repos": [], "status": "warn", "detail": "gitnexus not found"}
    try:
        proc = subprocess.run([gn, "list"], capture_output=True, text=True, timeout=8, check=False)
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        path_lines = [ln.split(":", 1)[1].strip() for ln in lines if ln.startswith("Path:")]
        repos = path_lines if path_lines else [ln for ln in lines if not ln.startswith(("Indexed", "No ", "-", "Total", "="))]
        count = 0 if "no indexed" in proc.stdout.lower() or "0 repositories" in proc.stdout.lower() else len(repos)
        return {
            "installed": True,
            "indexed_count": count,
            "repos": repos[:20],
            "status": "ok" if count > 0 else "warn",
            "detail": f"{count} indexed repo(s)" if count > 0 else "0 indexed repos — run 'gitnexus analyze <repo>'",
        }
    except Exception as exc:
        return {"installed": True, "indexed_count": 0, "repos": [], "status": "warn", "detail": str(exc)[:80]}


def audit_mcps() -> dict[str, Any]:
    home = pathlib.Path.home()
    mcp_paths = resolve_harness_mcp_paths(home)
    servers_checked: list[dict[str, Any]] = []
    harness_core: dict[str, set[str]] = {}
    core_expected = {"serena", "gitnexus", "context7"}

    def read_json(path: pathlib.Path) -> dict[str, Any]:
        return _read_json_safe(path, {})

    # 1. Antigravity
    ag_path = mcp_paths.get("antigravity", home / ".gemini" / "config" / "mcp_config.json")
    if ag_path.is_file():
        ag = read_json(ag_path)
        ag_names: set[str] = set()
        if (home / ".gemini" / "config" / "plugins" / "context7").is_dir():
            ag_names.add("context7")
        for name, spec in (ag.get("mcpServers") or {}).items():
            if not isinstance(spec, dict) or spec.get("disabled"):
                continue
            ag_names.add(name)
            url = spec.get("serverUrl") or spec.get("url")
            if url:
                st, det = probe_mcp_http(url, spec.get("headers") if isinstance(spec.get("headers"), dict) else None)
                servers_checked.append({"harness": "antigravity", "name": name, "kind": "http", "target": url, "status": st, "detail": det})
            elif spec.get("command"):
                ok = check_command_exists(spec.get("command"))
                servers_checked.append({"harness": "antigravity", "name": name, "kind": "stdio", "target": spec["command"], "status": "ok" if ok else "fail", "detail": "binary found" if ok else "missing binary"})
        harness_core["antigravity"] = ag_names & core_expected

    # 2. OpenCode
    oc_path = mcp_paths.get("opencode", home / ".config" / "opencode" / "opencode.json")
    if oc_path.is_file():
        oc = read_json(oc_path)
        oc_names: set[str] = set()
        mcp_tbl = oc.get("mcp") or {}
        for name, spec in mcp_tbl.items():
            if name == "servers" and isinstance(spec, dict):
                for sname, sspec in spec.items():
                    if isinstance(sspec, dict) and sspec.get("command"):
                        ok = check_command_exists(sspec.get("command"))
                        servers_checked.append({"harness": "opencode", "name": f"servers.{sname}", "kind": "local", "target": str(sspec["command"][0]), "status": "ok" if ok else "fail", "detail": "binary found" if ok else "missing binary"})
                continue
            if not isinstance(spec, dict) or spec.get("enabled") is False:
                continue
            oc_names.add(name)
            if spec.get("command"):
                ok = check_command_exists(spec.get("command"))
                cmd_disp = spec["command"][0] if isinstance(spec["command"], list) else spec["command"]
                servers_checked.append({"harness": "opencode", "name": name, "kind": "local", "target": str(cmd_disp), "status": "ok" if ok else "fail", "detail": "binary found" if ok else "missing binary"})
            elif spec.get("url"):
                servers_checked.append({"harness": "opencode", "name": name, "kind": "remote", "target": spec["url"], "status": "ok", "detail": "configured"})
        harness_core["opencode"] = oc_names & core_expected

    # 3. Codex
    cx_path = mcp_paths.get("codex", home / ".codex" / "config.toml")
    if cx_path.is_file():
        cx_txt = cx_path.read_text(encoding="utf-8-sig", errors="replace")
        cx_names = set(re.findall(r"^\[mcp_servers\.([A-Za-z0-9_-]+)\]", cx_txt, re.M))
        harness_core["codex"] = cx_names & core_expected

    drift = {h: sorted(core_expected - present) for h, present in harness_core.items() if core_expected - present}
    gitnexus_info = check_gitnexus_repos()
    return {
        "servers": servers_checked,
        "gitnexus": gitnexus_info,
        "harness_core_missing": drift,
    }


def run_ecosystem_checks(reg_path: pathlib.Path, include_mcp: bool = True) -> dict[str, Any]:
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

    mcp_report = audit_mcps() if include_mcp else None
    any_mcp_fail = bool(mcp_report and any(s["status"] == "fail" for s in mcp_report["servers"]))
    any_mcp_warn = bool(
        mcp_report
        and (
            any(s["status"] == "warn" for s in mcp_report["servers"])
            or mcp_report["gitnexus"]["status"] != "ok"
            or bool(mcp_report["harness_core_missing"])
        )
    )

    any_warn = any(a["status"] != "ok" for a in app_results) or any(t["status"] != "ok" for t in tc_results) or any_mcp_warn
    any_down = any(s["status"] == "down" for s in svc_results)
    overall = "fail" if any_mcp_fail else ("degraded" if (any_warn or any_down) else "ok")

    payload: dict[str, Any] = {
        "status": overall,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "registry": str(reg_path),
        "services": svc_results,
        "apps": app_results,
        "toolchains": tc_results,
    }
    if mcp_report is not None:
        payload["mcps"] = mcp_report
    return payload


def run_contract_smoke(reg_path: pathlib.Path) -> dict[str, Any]:
    if not reg_path.is_file():
        return {"status": "fail", "error": f"Registry not found: {reg_path}"}
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    contract_path = pathlib.Path(str(reg.get("contract") or ""))
    contract_ok = contract_path.is_file()
    contracts_dir = contract_path.parent if contract_ok else None
    contract_files = sorted(p.name for p in contracts_dir.glob("*.md")) if (contracts_dir and contracts_dir.is_dir()) else []

    # Check port collisions across registered services
    port_owners: dict[int, list[str]] = {}
    for name, meta in (reg.get("services") or {}).items():
        if isinstance(meta, dict) and meta.get("port"):
            port_owners.setdefault(int(meta["port"]), []).append(f"service:{name}")
    collisions = {str(p): owners for p, owners in port_owners.items() if len(owners) > 1}

    # Discover active initiatives in PC Manager/initiatives/
    pc_mgr = (reg.get("apps") or {}).get("pcManager") or {}
    init_dir = pathlib.Path(str(pc_mgr.get("initiativesDir") or ""))
    active_initiatives = (
        sorted(p.name for p in init_dir.glob("*.md") if p.name not in ("README.md", "_TEMPLATE.md"))
        if init_dir.is_dir()
        else []
    )

    status = "fail" if (not contract_ok or collisions) else "ok"
    return {
        "status": status,
        "contract_index": str(contract_path),
        "contract_exists": contract_ok,
        "contract_modules": contract_files,
        "port_collisions": collisions,
        "active_initiatives": active_initiatives,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check all services, apps, toolchains, and MCPs in ecosystem-registry.json.")
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY), help="Path to ecosystem-registry.json")
    parser.add_argument("--no-mcp", action="store_true", help="Skip MCP server & GitNexus audit")
    parser.add_argument("--contract", action="store_true", help="Run cross-repo contract, port-collision, and initiative smoke check")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument("--report", action="store_true", help="Write Markdown report to Downloads")
    args = parser.parse_args()

    if args.contract:
        c_res = run_contract_smoke(pathlib.Path(args.registry))
        if args.json:
            print(json.dumps(c_res, indent=2))
        else:
            print(f"Contract Smoke: {c_res['status'].upper()} | modules={len(c_res.get('contract_modules', []))} | collisions={len(c_res.get('port_collisions', {}))} | initiatives={len(c_res.get('active_initiatives', []))}")
        return 0 if c_res["status"] == "ok" else 1

    result = run_ecosystem_checks(pathlib.Path(args.registry), include_mcp=not args.no_mcp)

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
        if "mcps" in result:
            mcps = result["mcps"]
            print(f"GitNexus: {mcps['gitnexus']['detail']}")
            print(f"MCP servers checked: {len(mcps['servers'])}")
            for m in mcps["servers"]:
                if m["status"] != "ok":
                    print(f"  [{m['status'].upper():4}] {m['harness']}:{m['name']} -> {m['detail']}")
            if mcps["harness_core_missing"]:
                print(f"Harness core MCP drift: {mcps['harness_core_missing']}")

    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
