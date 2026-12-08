#!/usr/bin/env python3
"""Cross-harness MCP config syncer, dead-entry cleaner, and local ecosystem MCP wirer.

Zero third-party dependencies (Python 3 standard library only).
Never writes secrets into .agent-framework; reads local Bearer tokens at runtime
from %USERPROFILE%\\.local\\share\\ecosystem-secrets.json.
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import shutil
import sys
import tempfile
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ecosystem_common import (  # noqa: E402
    HOME,
    REGISTRY_PATH,
    SECRETS_PATH,
    load_harness_registry,
    read_json_safe,
    resolve_framework_home,
    resolve_harness_mcp_paths,
    write_json_atomic,
    write_text_atomic_no_bom,
)
from mcp_adapters import format_toml_mcp_block, get_adapter, is_dead_command  # noqa: E402

_HARNESS_PATHS = resolve_harness_mcp_paths()
ANTIGRAVITY_MCP = _HARNESS_PATHS.get("antigravity", HOME / ".gemini" / "config" / "mcp_config.json")
ANTIGRAVITY_ORPHAN_INFIGRAPH = HOME / ".gemini" / "antigravity" / "mcp" / "infigraph"
OPENCODE_CFG = _HARNESS_PATHS.get("opencode", HOME / ".config" / "opencode" / "opencode.json")
CODEX_CFG = _HARNESS_PATHS.get("codex", HOME / ".codex" / "config.toml")


def write_json_no_bom(path: pathlib.Path, data: dict[str, Any], dry_run: bool) -> None:
    write_json_atomic(path, data, dry_run=dry_run)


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
    canonical_proxy = resolve_framework_home() / "skills" / "ecosystem" / "scripts" / "ecosystem_mcp_proxy.py"
    proxy_script = canonical_proxy if canonical_proxy.is_file() else (SCRIPT_DIR / "ecosystem_mcp_proxy.py")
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
                "kind": "stdio",
                "command": python_exe,
                "args": [str(proxy_script), "--server", mcp_name],
            }
            continue
        entry: dict[str, Any] = {"kind": "http", "url": mcp_url}
        tok = tokens.get(tok_key)
        if tok:
            entry["headers"] = {"Authorization": f"Bearer {tok}"}
        out[mcp_name] = entry
    return out


def sync_harness(
    harness_id: str,
    core: dict[str, dict[str, Any]],
    *,
    wire_ecosystem: bool = False,
    clean_dead: bool = False,
    clean_orphans: bool = False,
    dry_run: bool = False,
    direct_http: bool = False,
    home: pathlib.Path | None = None,
    registry: dict[str, dict[str, Any]] | None = None,
    config_path_override: pathlib.Path | None = None,
) -> dict[str, Any]:
    reg = registry if registry is not None else load_harness_registry(home=home)
    key = harness_id.strip().lower()
    h_cfg = reg.get(key)
    if h_cfg is None:
        for entry in reg.values():
            if str(entry.get("name", "")).lower() == key:
                h_cfg = entry
                break
    if h_cfg is None:
        return {"path": None, "skipped": f"unknown_harness:{harness_id}", "actions": []}

    mcp_meta = h_cfg.get("mcp") or {}
    fmt = str(mcp_meta.get("format") or "none")
    cfg_path = config_path_override if config_path_override is not None else mcp_meta.get("config_path")
    eco = load_ecosystem_mcps(direct_http=direct_http) if wire_ecosystem else {}
    return get_adapter(fmt).sync(
        cfg_path,
        h_cfg,
        core,
        eco,
        wire_ecosystem=wire_ecosystem,
        clean_dead=clean_dead,
        clean_orphans=clean_orphans,
        dry_run=dry_run,
        backup_fn=backup_file,
    )


def sync_antigravity(
    core: dict[str, dict[str, Any]],
    wire_ecosystem: bool,
    clean_dead: bool,
    clean_orphans: bool,
    dry_run: bool,
    direct_http: bool = False,
) -> dict[str, Any]:
    reg = load_harness_registry()
    h_cfg = dict(reg.get("antigravity") or {"id": "antigravity", "mcp": {"format": "antigravity_json", "skip_core": ["context7"]}})
    mcp_meta = dict(h_cfg.get("mcp") or {})
    mcp_meta["orphan_dirs"] = [ANTIGRAVITY_ORPHAN_INFIGRAPH]
    h_cfg["mcp"] = mcp_meta
    eco = load_ecosystem_mcps(direct_http=direct_http) if wire_ecosystem else {}
    return get_adapter("antigravity_json").sync(
        ANTIGRAVITY_MCP,
        h_cfg,
        core,
        eco,
        wire_ecosystem=wire_ecosystem,
        clean_dead=clean_dead,
        clean_orphans=clean_orphans,
        dry_run=dry_run,
        backup_fn=backup_file,
    )


def sync_opencode(
    core: dict[str, dict[str, Any]],
    clean_dead: bool,
    dry_run: bool,
    wire_ecosystem: bool = False,
    direct_http: bool = False,
) -> dict[str, Any]:
    eco = load_ecosystem_mcps(direct_http=direct_http) if wire_ecosystem else {}
    return get_adapter("opencode_json").sync(
        OPENCODE_CFG,
        {"id": "opencode"},
        core,
        eco,
        wire_ecosystem=wire_ecosystem,
        clean_dead=clean_dead,
        clean_orphans=False,
        dry_run=dry_run,
        backup_fn=backup_file,
    )


def sync_codex(
    core: dict[str, dict[str, Any]],
    dry_run: bool,
    wire_ecosystem: bool = False,
    direct_http: bool = False,
) -> dict[str, Any]:
    eco = load_ecosystem_mcps(direct_http=direct_http) if wire_ecosystem else {}
    return get_adapter("codex_toml").sync(
        CODEX_CFG,
        {"id": "codex"},
        core,
        eco,
        wire_ecosystem=wire_ecosystem,
        clean_dead=False,
        clean_orphans=False,
        dry_run=dry_run,
        backup_fn=backup_file,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync Core Dev MCPs across harnesses and wire local ecosystem MCPs.")
    parser.add_argument("--wire-ecosystem", action="store_true", help="Wire obsidianAgentManager/ragManager/cloudManager using lazy stdio MCP proxies")
    parser.add_argument("--direct-http", action="store_true", help="Wire ecosystem MCPs as direct HTTP endpoints instead of lazy stdio proxies")
    parser.add_argument("--clean-dead", action="store_true", help="Remove MCP entries whose stdio executable is missing on disk")
    parser.add_argument("--clean-orphans", action="store_true", help="Remove orphaned harness MCP schema directories")
    parser.add_argument("--targets", default="all", help="Comma-separated harness targets or 'all'")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary (zero secret values)")
    args = parser.parse_args()

    reg = load_harness_registry()
    raw_targets = [t.strip().lower() for t in args.targets.split(",") if t.strip()]
    if not raw_targets or "all" in raw_targets:
        target_ids = [
            h_id for h_id, cfg in reg.items()
            if (cfg.get("mcp") or {}).get("format", "none") != "none"
        ]
    else:
        target_ids = raw_targets

    core = resolve_core_mcps()
    results: dict[str, Any] = {"dry_run": args.dry_run, "core_mcps": sorted(core.keys()), "harnesses": {}}

    for tid in target_ids:
        results["harnesses"][tid] = sync_harness(
            tid,
            core,
            wire_ecosystem=args.wire_ecosystem,
            clean_dead=args.clean_dead,
            clean_orphans=args.clean_orphans,
            dry_run=args.dry_run,
            direct_http=args.direct_http,
            registry=reg,
        )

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
