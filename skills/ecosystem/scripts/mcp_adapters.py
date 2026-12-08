#!/usr/bin/env python3
"""Pluggable MCP config sync and audit adapters for Agents Framework harnesses (stdlib only)."""

from __future__ import annotations

import json
import pathlib
import re
import shutil
from typing import Any, Callable, Protocol

from ecosystem_common import read_json_safe, write_json_atomic, write_text_atomic_no_bom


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


def format_toml_mcp_block(name: str, spec: dict[str, Any]) -> str:
    if spec["kind"] == "stdio":
        cmd_lit = json.dumps(spec["command"])
        args_lit = ", ".join(json.dumps(a) for a in spec["args"])
        return f"[mcp_servers.{name}]\ncommand = {cmd_lit}\nargs = [{args_lit}]\n"
    url_lit = json.dumps(spec["url"])
    return f"[mcp_servers.{name}]\nurl = {url_lit}\n"


class McpAdapter(Protocol):
    format_name: str

    def sync(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core: dict[str, dict[str, Any]],
        eco: dict[str, dict[str, Any]],
        *,
        wire_ecosystem: bool,
        clean_dead: bool,
        clean_orphans: bool,
        dry_run: bool,
        backup_fn: Callable[[pathlib.Path, bool], str | None],
    ) -> dict[str, Any]: ...

    def audit(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core_expected: set[str],
        *,
        probe_http_fn: Callable[..., tuple[str, str]],
        check_cmd_fn: Callable[[Any], bool],
    ) -> tuple[list[dict[str, Any]], set[str]]: ...


class AntigravityJsonAdapter:
    format_name = "antigravity_json"

    def sync(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core: dict[str, dict[str, Any]],
        eco: dict[str, dict[str, Any]],
        *,
        wire_ecosystem: bool,
        clean_dead: bool,
        clean_orphans: bool,
        dry_run: bool,
        backup_fn: Callable[[pathlib.Path, bool], str | None],
    ) -> dict[str, Any]:
        if config_path is None:
            return {"path": None, "skipped": "missing_config_path", "actions": []}
        mcp_meta = harness_cfg.get("mcp") or {}
        skip_core = set(mcp_meta.get("skip_core") or [])
        orphan_dirs = [pathlib.Path(d) for d in (mcp_meta.get("orphan_dirs") or [])]

        cfg = read_json_safe(config_path, {"mcpServers": {}})
        servers = cfg.setdefault("mcpServers", {})
        actions: list[str] = []

        if clean_dead:
            for name in list(servers.keys()):
                spec = servers[name]
                if isinstance(spec, dict) and spec.get("command") and is_dead_command(spec["command"]):
                    del servers[name]
                    actions.append(f"removed_dead:{name}")

        for name, c in core.items():
            if name in skip_core:
                continue
            if c["kind"] == "stdio":
                desired: dict[str, Any] = {"command": c["command"], "args": c["args"], "disabled": False}
            else:
                desired = {"serverUrl": c["url"]}
            if servers.get(name) != desired:
                servers[name] = desired
                actions.append(f"synced:{name}")

        if wire_ecosystem:
            for name, spec in eco.items():
                if spec["kind"] == "stdio":
                    entry: dict[str, Any] = {"command": spec["command"], "args": spec["args"], "disabled": False}
                else:
                    entry = {"serverUrl": spec["url"]}
                    if spec.get("headers"):
                        entry["headers"] = spec["headers"]
                if servers.get(name) != entry:
                    servers[name] = entry
                    actions.append(f"wired_ecosystem:{name}")

        bak = backup_fn(config_path, dry_run) if actions else None
        if actions:
            write_json_atomic(config_path, cfg, dry_run=dry_run)

        if clean_orphans:
            for odir in orphan_dirs:
                if odir.is_dir():
                    if not dry_run:
                        shutil.rmtree(odir)
                    actions.append(f"removed_orphan_cache:{odir.name}")

        return {"path": str(config_path), "backup": bak, "actions": actions}

    def audit(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core_expected: set[str],
        *,
        probe_http_fn: Callable[..., tuple[str, str]],
        check_cmd_fn: Callable[[Any], bool],
    ) -> tuple[list[dict[str, Any]], set[str]]:
        if config_path is None or not config_path.is_file():
            return ([], set())
        h_id = str(harness_cfg.get("id") or "antigravity")
        mcp_meta = harness_cfg.get("mcp") or {}
        ag = read_json_safe(config_path, {})
        present: set[str] = set()
        for cname, cdir in (mcp_meta.get("plugin_provided_core") or {}).items():
            if cdir and pathlib.Path(cdir).is_dir():
                present.add(str(cname))

        checked: list[dict[str, Any]] = []
        for name, spec in (ag.get("mcpServers") or {}).items():
            if not isinstance(spec, dict) or spec.get("disabled"):
                continue
            present.add(name)
            url = spec.get("serverUrl") or spec.get("url")
            if url:
                st, det = probe_http_fn(url, spec.get("headers") if isinstance(spec.get("headers"), dict) else None)
                checked.append({"harness": h_id, "name": name, "kind": "http", "target": url, "status": st, "detail": det})
            elif spec.get("command"):
                ok = check_cmd_fn(spec.get("command"))
                checked.append({
                    "harness": h_id,
                    "name": name,
                    "kind": "stdio",
                    "target": spec["command"],
                    "status": "ok" if ok else "fail",
                    "detail": "binary found" if ok else "missing binary",
                })
        return (checked, present & core_expected)


class OpenCodeJsonAdapter:
    format_name = "opencode_json"

    def sync(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core: dict[str, dict[str, Any]],
        eco: dict[str, dict[str, Any]],
        *,
        wire_ecosystem: bool,
        clean_dead: bool,
        clean_orphans: bool,
        dry_run: bool,
        backup_fn: Callable[[pathlib.Path, bool], str | None],
    ) -> dict[str, Any]:
        del harness_cfg, clean_orphans
        if config_path is None or not config_path.parent.is_dir():
            return {"path": str(config_path) if config_path else None, "skipped": "dir_not_present", "actions": []}

        cfg = read_json_safe(config_path, {"$schema": "https://opencode.ai/config.json", "mcp": {}})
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

        combined = dict(core)
        if wire_ecosystem:
            combined.update(eco)

        for name, c in combined.items():
            existing = mcp.get(name)
            enabled = False if isinstance(existing, dict) and existing.get("enabled") is False else True
            if c["kind"] == "stdio":
                desired: dict[str, Any] = {"type": "local", "command": [c["command"], *c["args"]], "enabled": enabled}
            else:
                desired = {"type": "remote", "url": c["url"], "enabled": enabled}
                if c.get("headers"):
                    desired["headers"] = c["headers"]
            if existing != desired:
                mcp[name] = desired
                tag = "wired_ecosystem" if (wire_ecosystem and name not in core) else "synced"
                actions.append(f"{tag}:{name}")

        bak = backup_fn(config_path, dry_run) if actions else None
        if actions:
            write_json_atomic(config_path, cfg, dry_run=dry_run)
        return {"path": str(config_path), "backup": bak, "actions": actions}

    def audit(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core_expected: set[str],
        *,
        probe_http_fn: Callable[..., tuple[str, str]],
        check_cmd_fn: Callable[[Any], bool],
    ) -> tuple[list[dict[str, Any]], set[str]]:
        del probe_http_fn
        if config_path is None or not config_path.is_file():
            return ([], set())
        h_id = str(harness_cfg.get("id") or "opencode")
        oc = read_json_safe(config_path, {})
        present: set[str] = set()
        checked: list[dict[str, Any]] = []
        mcp_tbl = oc.get("mcp") or {}
        for name, spec in mcp_tbl.items():
            if name == "servers" and isinstance(spec, dict):
                for sname, sspec in spec.items():
                    if isinstance(sspec, dict) and sspec.get("command"):
                        ok = check_cmd_fn(sspec.get("command"))
                        cmd_disp = sspec["command"][0] if isinstance(sspec["command"], list) else sspec["command"]
                        checked.append({
                            "harness": h_id,
                            "name": f"servers.{sname}",
                            "kind": "local",
                            "target": str(cmd_disp),
                            "status": "ok" if ok else "fail",
                            "detail": "binary found" if ok else "missing binary",
                        })
                continue
            if not isinstance(spec, dict) or spec.get("enabled") is False:
                continue
            present.add(name)
            if spec.get("command"):
                ok = check_cmd_fn(spec.get("command"))
                cmd_disp = spec["command"][0] if isinstance(spec["command"], list) else spec["command"]
                checked.append({
                    "harness": h_id,
                    "name": name,
                    "kind": "local",
                    "target": str(cmd_disp),
                    "status": "ok" if ok else "fail",
                    "detail": "binary found" if ok else "missing binary",
                })
            elif spec.get("url"):
                checked.append({
                    "harness": h_id,
                    "name": name,
                    "kind": "remote",
                    "target": spec["url"],
                    "status": "ok",
                    "detail": "configured",
                })
        return (checked, present & core_expected)


class CodexTomlAdapter:
    format_name = "codex_toml"

    def sync(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core: dict[str, dict[str, Any]],
        eco: dict[str, dict[str, Any]],
        *,
        wire_ecosystem: bool,
        clean_dead: bool,
        clean_orphans: bool,
        dry_run: bool,
        backup_fn: Callable[[pathlib.Path, bool], str | None],
    ) -> dict[str, Any]:
        del harness_cfg, clean_dead, clean_orphans
        if config_path is None or not config_path.parent.is_dir():
            return {"path": str(config_path) if config_path else None, "skipped": "dir_not_present", "actions": []}

        existing = config_path.read_text(encoding="utf-8-sig") if config_path.is_file() else ""
        updated = existing
        actions: list[str] = []

        combined = dict(core)
        if wire_ecosystem:
            combined.update(eco)

        for name, spec in combined.items():
            block = format_toml_mcp_block(name, spec)
            sec_re = re.compile(rf"(?ms)^\[mcp_servers\.{re.escape(name)}\]\n.*?(?=^\[|\Z)")
            m = sec_re.search(updated)
            tag = "wired_ecosystem" if (wire_ecosystem and name not in core) else "synced"
            if m:
                if m.group(0).strip() != block.strip():
                    updated = updated[: m.start()] + block + "\n" + updated[m.end() :].lstrip("\n")
                    actions.append(f"{tag}:{name}")
            else:
                if updated and not updated.endswith("\n"):
                    updated += "\n"
                if updated and not updated.endswith("\n\n"):
                    updated += "\n"
                updated += block
                actions.append(f"{tag}:{name}")

        bak = backup_fn(config_path, dry_run) if actions else None
        if actions and not dry_run:
            write_text_atomic_no_bom(config_path, updated)
        return {"path": str(config_path), "backup": bak, "actions": actions}

    def audit(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core_expected: set[str],
        *,
        probe_http_fn: Callable[..., tuple[str, str]],
        check_cmd_fn: Callable[[Any], bool],
    ) -> tuple[list[dict[str, Any]], set[str]]:
        del probe_http_fn, check_cmd_fn
        if config_path is None or not config_path.is_file():
            return ([], set())
        del harness_cfg
        cx_txt = config_path.read_text(encoding="utf-8-sig", errors="replace")
        cx_names = set(re.findall(r"^\[mcp_servers\.([A-Za-z0-9_-]+)\]", cx_txt, re.M))
        return ([], cx_names & core_expected)


class StandardMcpJsonAdapter:
    format_name = "standard_mcp_json"

    def sync(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core: dict[str, dict[str, Any]],
        eco: dict[str, dict[str, Any]],
        *,
        wire_ecosystem: bool,
        clean_dead: bool,
        clean_orphans: bool,
        dry_run: bool,
        backup_fn: Callable[[pathlib.Path, bool], str | None],
    ) -> dict[str, Any]:
        del harness_cfg, clean_orphans
        if config_path is None:
            return {"path": None, "skipped": "missing_config_path", "actions": []}
        cfg = read_json_safe(config_path, {"mcpServers": {}})
        servers = cfg.setdefault("mcpServers", {})
        actions: list[str] = []

        if clean_dead:
            for name in list(servers.keys()):
                spec = servers[name]
                if isinstance(spec, dict) and spec.get("command") and is_dead_command(spec["command"]):
                    del servers[name]
                    actions.append(f"removed_dead:{name}")

        combined = dict(core)
        if wire_ecosystem:
            combined.update(eco)

        for name, spec in combined.items():
            if spec["kind"] == "stdio":
                desired: dict[str, Any] = {"command": spec["command"], "args": spec["args"]}
            else:
                desired = {"url": spec["url"]}
                if spec.get("headers"):
                    desired["headers"] = spec["headers"]
            if servers.get(name) != desired:
                servers[name] = desired
                tag = "wired_ecosystem" if (wire_ecosystem and name not in core) else "synced"
                actions.append(f"{tag}:{name}")

        bak = backup_fn(config_path, dry_run) if actions else None
        if actions:
            write_json_atomic(config_path, cfg, dry_run=dry_run)
        return {"path": str(config_path), "backup": bak, "actions": actions}

    def audit(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core_expected: set[str],
        *,
        probe_http_fn: Callable[..., tuple[str, str]],
        check_cmd_fn: Callable[[Any], bool],
    ) -> tuple[list[dict[str, Any]], set[str]]:
        if config_path is None or not config_path.is_file():
            return ([], set())
        h_id = str(harness_cfg.get("id") or "standard")
        data = read_json_safe(config_path, {})
        present: set[str] = set()
        checked: list[dict[str, Any]] = []
        for name, spec in (data.get("mcpServers") or {}).items():
            if not isinstance(spec, dict) or spec.get("disabled"):
                continue
            present.add(name)
            url = spec.get("url") or spec.get("serverUrl")
            if url:
                st, det = probe_http_fn(url, spec.get("headers") if isinstance(spec.get("headers"), dict) else None)
                checked.append({"harness": h_id, "name": name, "kind": "http", "target": url, "status": st, "detail": det})
            elif spec.get("command"):
                ok = check_cmd_fn(spec.get("command"))
                checked.append({
                    "harness": h_id,
                    "name": name,
                    "kind": "stdio",
                    "target": spec["command"],
                    "status": "ok" if ok else "fail",
                    "detail": "binary found" if ok else "missing binary",
                })
        return (checked, present & core_expected)


class NoopMcpAdapter:
    format_name = "none"

    def sync(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core: dict[str, dict[str, Any]],
        eco: dict[str, dict[str, Any]],
        *,
        wire_ecosystem: bool,
        clean_dead: bool,
        clean_orphans: bool,
        dry_run: bool,
        backup_fn: Callable[[pathlib.Path, bool], str | None],
    ) -> dict[str, Any]:
        del config_path, harness_cfg, core, eco, wire_ecosystem, clean_dead, clean_orphans, dry_run, backup_fn
        return {"path": None, "skipped": "mcp_unsupported", "actions": []}

    def audit(
        self,
        config_path: pathlib.Path | None,
        harness_cfg: dict[str, Any],
        core_expected: set[str],
        *,
        probe_http_fn: Callable[..., tuple[str, str]],
        check_cmd_fn: Callable[[Any], bool],
    ) -> tuple[list[dict[str, Any]], set[str]]:
        del config_path, harness_cfg, core_expected, probe_http_fn, check_cmd_fn
        return ([], set())


ADAPTERS: dict[str, McpAdapter] = {
    "antigravity_json": AntigravityJsonAdapter(),
    "opencode_json": OpenCodeJsonAdapter(),
    "codex_toml": CodexTomlAdapter(),
    "standard_mcp_json": StandardMcpJsonAdapter(),
    "none": NoopMcpAdapter(),
}


def get_adapter(fmt: str) -> McpAdapter:
    if fmt not in ADAPTERS:
        raise ValueError(f"Unknown MCP adapter format: {fmt!r}")
    return ADAPTERS[fmt]
