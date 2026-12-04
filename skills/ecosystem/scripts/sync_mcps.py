#!/usr/bin/env python3
"""Cross-harness MCP config syncer, dead-entry cleaner, and local ecosystem MCP wirer.

Zero third-party dependencies (Python 3 standard library only).
Never writes secrets into .agent-templates; reads local Bearer tokens at runtime
from %USERPROFILE%\\.local\\share\\ecosystem-secrets.json.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
from typing import Any

HOME = pathlib.Path.home()
REGISTRY_PATH = HOME / ".local" / "share" / "ecosystem-registry.json"
SECRETS_PATH = HOME / ".local" / "share" / "ecosystem-secrets.json"

ANTIGRAVITY_MCP = HOME / ".gemini" / "config" / "mcp_config.json"
ANTIGRAVITY_ORPHAN_INFIGRAPH = HOME / ".gemini" / "antigravity" / "mcp" / "infigraph"
OPENCODE_CFG = HOME / ".config" / "opencode" / "opencode.json"
CLAUDE_CFG = HOME / ".claude.json"
CODEX_CFG = HOME / ".codex" / "config.toml"


def read_json_safe(path: pathlib.Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.is_file():
        return dict(default or {})
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8")
    if not text.strip():
        return dict(default or {})
    return json.loads(text)


def write_json_no_bom(path: pathlib.Path, data: dict[str, Any], dry_run: bool) -> None:
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def backup_file(path: pathlib.Path, dry_run: bool) -> str | None:
    if dry_run or not path.is_file():
        return None
    bak_dir = pathlib.Path(tempfile.gettempdir()) / "mcp-sync-bak"
    bak_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = bak_dir / f"{path.name}.{stamp}.bak"
    shutil.copy2(path, dest)
    return str(dest)


def resolve_core_mcps() -> dict[str, dict[str, Any]]:
    """Detect available core dev MCPs on this workstation without hardcoding dead binaries."""
    core: dict[str, dict[str, Any]] = {}

    serena_bin = shutil.which("serena") or str(HOME / ".local" / "bin" / "serena.exe")
    if pathlib.Path(serena_bin).is_file():
        core["serena"] = {
            "kind": "stdio",
            "command": str(pathlib.Path(serena_bin)),
            "args": ["start-mcp-server", "--context", "ide"],
        }

    gitnexus_bin = shutil.which("gitnexus") or str(
        HOME / "AppData" / "Roaming" / "npm" / "gitnexus.cmd"
    )
    if pathlib.Path(gitnexus_bin).is_file():
        core["gitnexus"] = {
            "kind": "stdio",
            "command": str(pathlib.Path(gitnexus_bin)),
            "args": ["mcp"],
        }

    core["context7"] = {
        "kind": "http",
        "url": "https://mcp.context7.com/mcp",
    }
    return core


def _resolve_python_exe(reg: dict[str, Any]) -> str:
    py_cfg = (reg.get("toolchains") or {}).get("python")
    if py_cfg and pathlib.Path(str(py_cfg)).is_file():
        return str(py_cfg)
    if sys.executable and "WindowsApps" not in sys.executable and pathlib.Path(sys.executable).is_file():
        return sys.executable
    return shutil.which("python") or sys.executable


def load_ecosystem_mcps(*, direct_http: bool = False) -> dict[str, dict[str, Any]]:
    """Build local ecosystem MCP definitions (lazy stdio proxy by default; direct HTTP fallback)."""
    if not REGISTRY_PATH.is_file():
        return {}
    reg = read_json_safe(REGISTRY_PATH)
    sec = read_json_safe(SECRETS_PATH)
    tokens = sec.get("tokens", {}) or {}
    services = reg.get("services", {}) or {}
    canonical_proxy = HOME / ".agent-templates" / "skills" / "ecosystem" / "scripts" / "ecosystem_mcp_proxy.py"
    proxy_script = canonical_proxy if canonical_proxy.is_file() else (pathlib.Path(__file__).resolve().parent / "ecosystem_mcp_proxy.py")
    python_exe = _resolve_python_exe(reg)

    mapping = [
        ("obsidianAgentManager", "obsidian-agent-manager", "obsidianAgentManager"),
        ("ragManager", "rag-manager", "ragManager"),
        ("cloudManager", "cloud-manager", "cloudManager"),
    ]
    out: dict[str, dict[str, Any]] = {}
    for svc_key, mcp_name, tok_key in mapping:
        svc = services.get(svc_key) or {}
        mcp_url = svc.get("mcp")
        if not mcp_url:
            continue
        if not direct_http and proxy_script.is_file():
            out[mcp_name] = {
                "command": python_exe,
                "args": [str(proxy_script), "--server", mcp_name],
                "disabled": False,
            }
            continue
        entry: dict[str, Any] = {"serverUrl": mcp_url}
        tok = tokens.get(tok_key)
        if tok:
            entry["headers"] = {"Authorization": f"Bearer {tok}"}
        out[mcp_name] = entry
    return out


def is_dead_command(cmd: str | list[str] | None) -> bool:
    if not cmd:
        return False
    exe = cmd[0] if isinstance(cmd, list) else cmd
    if not exe:
        return False
    p = pathlib.Path(exe)
    if p.is_absolute() or "\\" in exe or "/" in exe:
        return not p.is_file()
    return shutil.which(exe) is None


def sync_antigravity(
    core: dict[str, dict[str, Any]],
    wire_ecosystem: bool,
    clean_dead: bool,
    clean_orphans: bool,
    dry_run: bool,
    direct_http: bool = False,
) -> dict[str, Any]:
    cfg = read_json_safe(ANTIGRAVITY_MCP, {"mcpServers": {}})
    servers = cfg.setdefault("mcpServers", {})
    actions: list[str] = []

    if clean_dead:
        for name in list(servers.keys()):
            spec = servers[name]
            if isinstance(spec, dict) and spec.get("command") and is_dead_command(spec["command"]):
                del servers[name]
                actions.append(f"removed_dead:{name}")

    # Note: context7 comes from the installed Antigravity context7 plugin; do not duplicate it here
    for name in ("serena", "gitnexus"):
        if name not in core:
            continue
        c = core[name]
        if c["kind"] == "stdio":
            desired = {"command": c["command"], "args": c["args"], "disabled": False}
        else:
            desired = {"serverUrl": c["url"]}
        if servers.get(name) != desired:
            servers[name] = desired
            actions.append(f"synced:{name}")

    if wire_ecosystem:
        eco_mcps = load_ecosystem_mcps(direct_http=direct_http)
        for name, entry in eco_mcps.items():
            if servers.get(name) != entry:
                servers[name] = entry
                actions.append(f"wired_ecosystem:{name}")

    bak = backup_file(ANTIGRAVITY_MCP, dry_run) if actions else None
    if actions:
        write_json_no_bom(ANTIGRAVITY_MCP, cfg, dry_run)

    if clean_orphans and ANTIGRAVITY_ORPHAN_INFIGRAPH.is_dir():
        if not dry_run:
            shutil.rmtree(ANTIGRAVITY_ORPHAN_INFIGRAPH)
        actions.append("removed_orphan_cache:infigraph")

    return {"path": str(ANTIGRAVITY_MCP), "backup": bak, "actions": actions}


def sync_opencode(core: dict[str, dict[str, Any]], clean_dead: bool, dry_run: bool) -> dict[str, Any]:
    if not OPENCODE_CFG.parent.is_dir():
        return {"path": str(OPENCODE_CFG), "skipped": "dir_not_present", "actions": []}
    cfg = read_json_safe(OPENCODE_CFG, {"$schema": "https://opencode.ai/config.json", "mcp": {}})
    mcp = cfg.setdefault("mcp", {})
    actions: list[str] = []

    if clean_dead:
        for name in list(mcp.keys()):
            if name == "servers" and isinstance(mcp[name], dict):
                for sname in list(mcp[name].keys()):
                    sspec = mcp[name][sname]
                    if isinstance(sspec, dict) and is_dead_command(sspec.get("command")):
                        del mcp[name][sname]
                        actions.append(f"removed_dead:servers.{sname}")
                continue
            spec = mcp[name]
            if isinstance(spec, dict) and is_dead_command(spec.get("command")):
                del mcp[name]
                actions.append(f"removed_dead:{name}")

    for name, c in core.items():
        existing = mcp.get(name)
        enabled = False if isinstance(existing, dict) and existing.get("enabled") is False else True
        if c["kind"] == "stdio":
            desired = {"type": "local", "command": [c["command"], *c["args"]], "enabled": enabled}
        else:
            desired = {"type": "remote", "url": c["url"], "enabled": enabled}
        if existing != desired:
            mcp[name] = desired
            actions.append(f"synced:{name}")

    bak = backup_file(OPENCODE_CFG, dry_run) if actions else None
    if actions:
        write_json_no_bom(OPENCODE_CFG, cfg, dry_run)
    return {"path": str(OPENCODE_CFG), "backup": bak, "actions": actions}


def sync_claude(core: dict[str, dict[str, Any]], clean_dead: bool, dry_run: bool) -> dict[str, Any]:
    if not (HOME / ".claude").is_dir():
        return {"path": str(CLAUDE_CFG), "skipped": "dir_not_present", "actions": []}
    cfg = read_json_safe(CLAUDE_CFG, {})
    servers = cfg.setdefault("mcpServers", {})
    actions: list[str] = []

    if clean_dead:
        for name in list(servers.keys()):
            spec = servers[name]
            if isinstance(spec, dict) and spec.get("command") and is_dead_command(spec["command"]):
                del servers[name]
                actions.append(f"removed_dead:{name}")

    for name, c in core.items():
        if c["kind"] == "stdio":
            desired = {"type": "stdio", "command": c["command"], "args": c["args"]}
        else:
            desired = {"type": "http", "url": c["url"]}
        if servers.get(name) != desired:
            servers[name] = desired
            actions.append(f"synced:{name}")

    bak = backup_file(CLAUDE_CFG, dry_run) if actions else None
    if actions:
        write_json_no_bom(CLAUDE_CFG, cfg, dry_run)
    return {"path": str(CLAUDE_CFG), "backup": bak, "actions": actions}


def format_toml_mcp_block(name: str, spec: dict[str, Any]) -> str:
    if spec["kind"] == "stdio":
        cmd_lit = json.dumps(spec["command"])
        args_lit = ", ".join(json.dumps(a) for a in spec["args"])
        return f"[mcp_servers.{name}]\ncommand = {cmd_lit}\nargs = [{args_lit}]\n"
    url_lit = json.dumps(spec["url"])
    return f"[mcp_servers.{name}]\nurl = {url_lit}\n"


def sync_codex(core: dict[str, dict[str, Any]], dry_run: bool) -> dict[str, Any]:
    if not CODEX_CFG.parent.is_dir():
        return {"path": str(CODEX_CFG), "skipped": "dir_not_present", "actions": []}
    existing = CODEX_CFG.read_text(encoding="utf-8-sig") if CODEX_CFG.is_file() else ""
    updated = existing
    actions: list[str] = []

    for name, spec in core.items():
        block = format_toml_mcp_block(name, spec)
        sec_re = re.compile(rf"(?ms)^\[mcp_servers\.{re.escape(name)}\]\n.*?(?=^\[|\Z)")
        m = sec_re.search(updated)
        if m:
            if m.group(0).strip() != block.strip():
                updated = updated[: m.start()] + block + "\n" + updated[m.end() :].lstrip("\n")
                actions.append(f"synced:{name}")
        else:
            if updated and not updated.endswith("\n"):
                updated += "\n"
            if updated and not updated.endswith("\n\n"):
                updated += "\n"
            updated += block
            actions.append(f"synced:{name}")

    bak = backup_file(CODEX_CFG, dry_run) if actions else None
    if actions and not dry_run:
        CODEX_CFG.parent.mkdir(parents=True, exist_ok=True)
        CODEX_CFG.write_text(updated, encoding="utf-8")
    return {"path": str(CODEX_CFG), "backup": bak, "actions": actions}


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync Core Dev MCPs across harnesses and wire local ecosystem MCPs.")
    parser.add_argument("--wire-ecosystem", action="store_true", help="Wire obsidianAgentManager/ragManager/cloudManager into Antigravity using lazy stdio MCP proxies")
    parser.add_argument("--direct-http", action="store_true", help="Wire ecosystem MCPs as direct serverUrl HTTP endpoints instead of lazy stdio proxies")
    parser.add_argument("--clean-dead", action="store_true", help="Remove MCP entries whose stdio executable is missing on disk")
    parser.add_argument("--clean-orphans", action="store_true", help="Remove orphaned Antigravity mcp/infigraph schema directory")
    parser.add_argument("--targets", default="antigravity,opencode,claude,codex", help="Comma-separated harness targets")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary (zero secret values)")
    args = parser.parse_args()

    targets = {t.strip().lower() for t in args.targets.split(",") if t.strip()}
    core = resolve_core_mcps()
    results: dict[str, Any] = {"dry_run": args.dry_run, "core_mcps": sorted(core.keys()), "harnesses": {}}

    if "antigravity" in targets:
        results["harnesses"]["antigravity"] = sync_antigravity(
            core, args.wire_ecosystem, args.clean_dead, args.clean_orphans, args.dry_run, args.direct_http
        )
    if "opencode" in targets:
        results["harnesses"]["opencode"] = sync_opencode(core, args.clean_dead, args.dry_run)
    if "claude" in targets:
        results["harnesses"]["claude"] = sync_claude(core, args.clean_dead, args.dry_run)
    if "codex" in targets:
        results["harnesses"]["codex"] = sync_codex(core, args.dry_run)

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        mode = "[DRY-RUN] " if args.dry_run else ""
        print(f"{mode}Core MCPs detected: {', '.join(results['core_mcps'])}")
        for hname, hres in results["harnesses"].items():
            acts = hres.get("actions") or ([hres["skipped"]] if "skipped" in hres else ["up_to_date"])
            print(f"  {hname:12}: {', '.join(acts)} ({hres['path']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
