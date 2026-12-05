#!/usr/bin/env python3
"""Shared helpers for Agents Framework ecosystem scripts (Python 3 stdlib only).

Provides framework-home resolution (AGENT_FRAMEWORK_HOME -> .agent-framework -> .agent-templates),
sync-manifest loading, crash-safe atomic UTF-8 no-BOM file writes, harness MCP path lookup,
and Obsidian Agent Manager bridge wake/health utilities.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

HOME = pathlib.Path.home()
REGISTRY_PATH = HOME / ".local" / "share" / "ecosystem-registry.json"
SECRETS_PATH = HOME / ".local" / "share" / "ecosystem-secrets.json"


def resolve_framework_home() -> pathlib.Path:
    """Resolve Agents Framework root (supports future .agent-templates -> .agent-framework cutover)."""
    env_home = os.environ.get("AGENT_FRAMEWORK_HOME", "").strip()
    if env_home:
        p = pathlib.Path(env_home)
        if p.is_dir():
            return p
    for cand in (
        pathlib.Path(__file__).resolve().parents[3],
        HOME / ".agent-framework",
        HOME / ".agent-templates",
    ):
        if (cand / "sync-manifest.json").is_file() or (cand / "AGENTS.md").is_file():
            return cand
    return HOME / ".agent-templates"


def read_json_safe(path: pathlib.Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.is_file():
        return dict(default or {})
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8")
    if not text.strip():
        return dict(default or {})
    return json.loads(text)


def write_text_atomic_no_bom(path: pathlib.Path, content: str) -> None:
    """Write UTF-8 text without BOM via same-directory temp file + os.replace()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def write_json_atomic(path: pathlib.Path, data: dict[str, Any], dry_run: bool = False) -> None:
    if dry_run:
        return
    write_text_atomic_no_bom(path, json.dumps(data, indent=2) + "\n")


def load_sync_manifest() -> dict[str, Any]:
    return read_json_safe(resolve_framework_home() / "sync-manifest.json", {})


def resolve_harness_mcp_paths(home: pathlib.Path | None = None) -> dict[str, pathlib.Path]:
    """Return harness MCP config paths from sync-manifest.json with safe defaults (no Claude)."""
    base = home or HOME
    defaults = {
        "antigravity": base / ".gemini" / "config" / "mcp_config.json",
        "opencode": base / ".config" / "opencode" / "opencode.json",
        "codex": base / ".codex" / "config.toml",
    }
    manifest = load_sync_manifest()
    harnesses = manifest.get("harnesses") or {}
    out: dict[str, pathlib.Path] = {}
    for h_name, cfg in harnesses.items():
        if isinstance(cfg, dict) and cfg.get("mcp_config"):
            out[h_name.lower()] = base / pathlib.Path(cfg["mcp_config"])
    return out or defaults


def resolve_obsidian_vault_name(default: str = "Nihon") -> str:
    """Read Obsidian vault name from ecosystem-registry.json, falling back to default."""
    reg = read_json_safe(REGISTRY_PATH, {})
    vault = ((reg.get("apps") or {}).get("obsidian") or {}).get("vaultName")
    return str(vault).strip() if vault else default


def find_obsidian_executable(explicit_exe: str | None = None) -> pathlib.Path | None:
    if explicit_exe:
        p = pathlib.Path(explicit_exe)
        if p.is_file():
            return p
    if REGISTRY_PATH.is_file():
        try:
            reg = read_json_safe(REGISTRY_PATH, {})
            exe = (reg.get("apps") or {}).get("obsidian", {}).get("executable")
            if exe and pathlib.Path(exe).is_file():
                return pathlib.Path(exe)
        except Exception:
            pass
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            cand = pathlib.Path(local_app) / "Programs" / "Obsidian" / "Obsidian.exe"
            if cand.is_file():
                return cand
    found = shutil.which("obsidian") or shutil.which("Obsidian")
    return pathlib.Path(found) if found else None


def probe_agent_manager_health(port: int = 27125, timeout: float = 1.5) -> dict[str, Any] | None:
    url = f"http://127.0.0.1:{port}/health"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None
    return None


def is_obsidian_process_running() -> bool:
    if os.name == "nt":
        try:
            out = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq Obsidian.exe", "/NH"],
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout
            return "Obsidian.exe" in out
        except Exception:
            return False
    try:
        res = subprocess.run(["pgrep", "-xi", "obsidian"], capture_output=True, timeout=5)
        return res.returncode == 0
    except Exception:
        return False


def ensure_obsidian_running(
    vault_name: str | None = None,
    port: int = 27125,
    wait_seconds: int = 15,
    no_launch: bool = False,
    explicit_exe: str | None = None,
) -> dict[str, Any]:
    effective_vault = vault_name or resolve_obsidian_vault_name()
    health = probe_agent_manager_health(port=port)
    proc_running = is_obsidian_process_running()
    if health and health.get("ok"):
        active_vault = health.get("vaultName")
        return {
            "ok": True,
            "status": "already_running",
            "launched": False,
            "process_running": True,
            "bridge_ready": True,
            "bridge_url": f"http://127.0.0.1:{port}",
            "active_vault": active_vault,
            "vault_matches": (vault_name is None or active_vault == effective_vault),
        }

    if proc_running and not health:
        launched = False
        if effective_vault and not no_launch and os.name == "nt":
            os.startfile(f"obsidian://open?vault={urllib.parse.quote(effective_vault)}")  # type: ignore[attr-defined]
            launched = True
            deadline = time.monotonic() + min(wait_seconds, 10)
            while time.monotonic() < deadline:
                health = probe_agent_manager_health(port=port)
                if health and health.get("ok"):
                    return {
                        "ok": True,
                        "status": "already_running_uri_opened",
                        "launched": launched,
                        "process_running": True,
                        "bridge_ready": True,
                        "bridge_url": f"http://127.0.0.1:{port}",
                        "active_vault": health.get("vaultName"),
                        "vault_matches": (vault_name is None or health.get("vaultName") == effective_vault),
                    }
                time.sleep(0.5)
        return {
            "ok": True,
            "status": "process_running_no_bridge",
            "launched": launched,
            "process_running": True,
            "bridge_ready": False,
            "bridge_url": None,
            "active_vault": None,
            "vault_matches": None,
        }

    if no_launch:
        return {
            "ok": False,
            "status": "not_running",
            "launched": False,
            "process_running": False,
            "bridge_ready": False,
            "bridge_url": None,
            "active_vault": None,
            "vault_matches": None,
        }

    exe = find_obsidian_executable(explicit_exe)
    if exe is None and not (effective_vault and os.name == "nt"):
        return {
            "ok": False,
            "status": "executable_not_found",
            "launched": False,
            "process_running": False,
            "bridge_ready": False,
            "bridge_url": None,
            "active_vault": None,
            "vault_matches": None,
        }

    if effective_vault and os.name == "nt":
        os.startfile(f"obsidian://open?vault={urllib.parse.quote(effective_vault)}")  # type: ignore[attr-defined]
    elif os.name == "nt":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen([str(exe)], creationflags=flags, close_fds=True)
    else:
        subprocess.Popen([str(exe)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    deadline = time.monotonic() + max(1, wait_seconds)
    while time.monotonic() < deadline:
        health = probe_agent_manager_health(port=port)
        if health and health.get("ok"):
            active_vault = health.get("vaultName")
            return {
                "ok": True,
                "status": "launched",
                "launched": True,
                "process_running": True,
                "bridge_ready": True,
                "bridge_url": f"http://127.0.0.1:{port}",
                "active_vault": active_vault,
                "vault_matches": (vault_name is None or active_vault == effective_vault),
            }
        if is_obsidian_process_running() and time.monotonic() + 1 >= deadline:
            break
        time.sleep(0.5)

    proc_now = is_obsidian_process_running()
    return {
        "ok": proc_now,
        "status": "launched_no_bridge" if proc_now else "launch_timeout",
        "launched": True,
        "process_running": proc_now,
        "bridge_ready": False,
        "bridge_url": None,
        "active_vault": None,
        "vault_matches": None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Shared ecosystem utilities.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_obs = sub.add_parser("ensure-obsidian", help="Ensure Obsidian and Agent Manager bridge are running.")
    p_obs.add_argument("--vault-name", help="Optional vault name (defaults to ecosystem-registry.json)")
    p_obs.add_argument("--port", type=int, default=27125)
    p_obs.add_argument("--wait", type=int, default=15)
    p_obs.add_argument("--no-launch", action="store_true")
    p_obs.add_argument("--obsidian-exe")
    p_obs.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.cmd == "ensure-obsidian":
        obs = ensure_obsidian_running(
            vault_name=args.vault_name,
            port=args.port,
            wait_seconds=args.wait,
            no_launch=args.no_launch,
            explicit_exe=args.obsidian_exe,
        )
        if args.json:
            print(json.dumps(obs, indent=2))
        else:
            print(
                f"Obsidian: {obs['status']} | process={obs['process_running']} | "
                f"bridge_ready={obs['bridge_ready']} | active_vault={obs['active_vault']}"
            )
        return 0 if obs["ok"] else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
