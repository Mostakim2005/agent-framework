#!/usr/bin/env python3
"""Deterministic Windows CPU power profile manager (Python 3 stdlib only).

Manages and verifies Windows power schemes, CPU frequency caps (PROCFREQMAX),
and processor boost modes (PERFBOOSTMODE) without touching integrated GPU clocks.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Any, Callable

SUB_PROCESSOR = "54533251-82be-4824-96c1-47b60b740d00"
SUB_SLEEP = "238c9fa8-0aad-41ed-83f4-97be242c8f20"
SUB_VIDEO = "7516b95f-f776-4464-8c53-06167f40cc99"

GUID_PROCFREQMAX = "75b0ae3f-bce0-45a7-8c89-c9611c25e100"
GUID_PERFBOOSTMODE = "be337238-0d82-4146-a960-4f3749d470c7"
GUID_PROCTHROTTLEMIN = "893dee8e-2bef-41e0-89c6-b55d0929964c"
GUID_PROCTHROTTLEMAX = "bc5038f7-23e0-4960-96da-33abaf5935ec"
GUID_STANDBYIDLE = "29f6c1db-86da-48c5-9fdb-f2b67b1f44da"
GUID_VIDEOIDLE = "3c0bc021-c8a8-4e07-a973-6b14cbcb2b7e"

BALANCED_GUID = "381b4222-f694-41f0-9685-ff5bb260df2e"

BOOST_MODES: dict[str, int] = {
    "disabled": 0,
    "enabled": 1,
    "aggressive": 2,
    "efficient-enabled": 3,
    "efficient-aggressive": 4,
    "aggressive-guaranteed": 5,
    "efficient-aggressive-guaranteed": 6,
}
BOOST_LABELS: dict[int, str] = {
    0: "Disabled",
    1: "Enabled",
    2: "Aggressive",
    3: "Efficient Enabled",
    4: "Efficient Aggressive",
    5: "Aggressive At Guaranteed",
    6: "Efficient Aggressive At Guaranteed",
}

PRESETS: dict[str, dict[str, Any]] = {
    "cool": {
        "name": "RAG Cool Embedding (<4 GHz)",
        "preferred_guid": "a155d885-af23-4c03-8cc7-c8e5ed705b1b",
        "aliases": ("cool", "rag-cool", "embedding-cool"),
        "default_max_freq_mhz": 3850,
        "boost_mode": 3,
        "sleep_sec": 0,
        "display_sec": 1800,
        "create_if_missing": True,
    },
    "balanced-cap": {
        "name": "RAG Balanced Embedding (<4 GHz)",
        "preferred_guid": "804b15c3-df30-489b-b92f-1a5c1d8b33cb",
        "aliases": ("balanced-cap", "rag-balanced", "embedding-balanced"),
        "default_max_freq_mhz": 3950,
        "boost_mode": 3,
        "sleep_sec": 0,
        "display_sec": 1800,
        "create_if_missing": True,
    },
    "perf-4200": {
        "name": "CPU Performance (4.2 GHz)",
        "preferred_guid": None,
        "aliases": ("perf-4200", "4.2", "4200", "4.2ghz", "gaming-4200"),
        "default_max_freq_mhz": 4200,
        "boost_mode": 3,
        "sleep_sec": 0,
        "display_sec": 1800,
        "create_if_missing": True,
    },
    "stock": {
        "name": "Balanced",
        "preferred_guid": BALANCED_GUID,
        "aliases": ("stock", "turbo", "factory", "balanced", "unlimited"),
        "default_max_freq_mhz": 0,
        "boost_mode": 2,
        "sleep_sec": 0,
        "display_sec": 1800,
        "create_if_missing": False,
    },
}

SCHEME_LINE_RE = re.compile(
    r"Power Scheme GUID:\s*([0-9a-fA-F-]{36})\s+\((.+?)\)\s*(\*)?\s*$"
)
AC_INDEX_RE = re.compile(r"Current AC Power Setting Index:\s*(0x[0-9a-fA-F]+|\d+)")
DC_INDEX_RE = re.compile(r"Current DC Power Setting Index:\s*(0x[0-9a-fA-F]+|\d+)")
GUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

RunnerFn = Callable[[list[str]], tuple[int, str, str]]


def _hidden_subprocess_kwargs() -> dict[str, Any]:
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if flags:
            return {"creationflags": flags}
    return {}


def default_runner(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(
        ["powercfg", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        **_hidden_subprocess_kwargs(),
    )
    return proc.returncode, proc.stdout, proc.stderr


def parse_powercfg_list(output: str) -> list[dict[str, Any]]:
    schemes: list[dict[str, Any]] = []
    for line in output.splitlines():
        m = SCHEME_LINE_RE.search(line.strip())
        if not m:
            continue
        schemes.append(
            {
                "guid": m.group(1).lower(),
                "name": m.group(2).strip(),
                "active": bool(m.group(3)),
            }
        )
    return schemes


def parse_ac_dc_indices(output: str) -> tuple[int | None, int | None]:
    ac_val: int | None = None
    dc_val: int | None = None
    m_ac = AC_INDEX_RE.search(output)
    if m_ac:
        ac_val = int(m_ac.group(1), 0)
    m_dc = DC_INDEX_RE.search(output)
    if m_dc:
        dc_val = int(m_dc.group(1), 0)
    return ac_val, dc_val


def match_preset_key(target: str) -> str | None:
    norm = target.strip().lower()
    for key, spec in PRESETS.items():
        if norm == key or norm in spec["aliases"] or norm == spec["name"].lower():
            return key
    return None


def find_scheme_for_preset(schemes: list[dict[str, Any]], preset_key: str) -> dict[str, Any] | None:
    spec = PRESETS[preset_key]
    pref_guid = (spec.get("preferred_guid") or "").lower()
    if pref_guid:
        for s in schemes:
            if s["guid"] == pref_guid:
                return s
    target_name = str(spec["name"]).lower()
    for s in schemes:
        if s["name"].lower() == target_name:
            return s
    return None


def resolve_scheme(schemes: list[dict[str, Any]], target: str | None) -> dict[str, Any]:
    if not target:
        for s in schemes:
            if s["active"]:
                return s
        raise ValueError("No active Windows power scheme found")

    raw = target.strip()
    if GUID_RE.match(raw):
        low = raw.lower()
        for s in schemes:
            if s["guid"] == low:
                return s
        raise ValueError(f"Power scheme GUID not found: {raw}")

    preset_key = match_preset_key(raw)
    if preset_key:
        found = find_scheme_for_preset(schemes, preset_key)
        if found:
            return found
        raise ValueError(
            f"Preset '{preset_key}' ({PRESETS[preset_key]['name']}) is not created yet; run 'ensure' first"
        )

    exact = [s for s in schemes if s["name"].lower() == raw.lower()]
    if len(exact) == 1:
        return exact[0]

    partial = [s for s in schemes if raw.lower() in s["name"].lower()]
    if len(partial) == 1:
        return partial[0]
    if len(partial) > 1:
        names = ", ".join(f"{s['name']} ({s['guid']})" for s in partial)
        raise ValueError(f"Ambiguous power scheme '{raw}'; matches: {names}")

    raise ValueError(f"Power scheme '{raw}' not found")


def inspect_scheme(guid: str, runner: RunnerFn) -> dict[str, Any]:
    _, freq_out, _ = runner(["/qh", guid, SUB_PROCESSOR, GUID_PROCFREQMAX])
    _, boost_out, _ = runner(["/qh", guid, SUB_PROCESSOR, GUID_PERFBOOSTMODE])
    _, min_out, _ = runner(["/qh", guid, SUB_PROCESSOR, GUID_PROCTHROTTLEMIN])
    _, max_out, _ = runner(["/qh", guid, SUB_PROCESSOR, GUID_PROCTHROTTLEMAX])
    _, sleep_out, _ = runner(["/qh", guid, SUB_SLEEP, GUID_STANDBYIDLE])
    _, video_out, _ = runner(["/qh", guid, SUB_VIDEO, GUID_VIDEOIDLE])

    freq_ac, freq_dc = parse_ac_dc_indices(freq_out)
    boost_ac, boost_dc = parse_ac_dc_indices(boost_out)
    min_ac, _ = parse_ac_dc_indices(min_out)
    max_ac, _ = parse_ac_dc_indices(max_out)
    sleep_ac, _ = parse_ac_dc_indices(sleep_out)
    video_ac, _ = parse_ac_dc_indices(video_out)

    return {
        "ac_max_freq_mhz": freq_ac,
        "dc_max_freq_mhz": freq_dc,
        "ac_boost_mode": boost_ac,
        "ac_boost_label": BOOST_LABELS.get(boost_ac, "Unknown") if boost_ac is not None else None,
        "dc_boost_mode": boost_dc,
        "ac_min_throttle_pct": min_ac,
        "ac_max_throttle_pct": max_ac,
        "ac_sleep_sec": sleep_ac,
        "ac_display_off_sec": video_ac,
    }


def _run_checked(args: list[str], runner: RunnerFn, dry_run: bool, log: list[str]) -> str:
    cmd_str = "powercfg " + " ".join(args)
    log.append(cmd_str)
    if dry_run:
        return ""
    rc, out, err = runner(args)
    if rc != 0:
        raise RuntimeError(f"{cmd_str} failed (exit {rc}): {(err or out).strip()}")
    return out


def get_schemes(runner: RunnerFn) -> list[dict[str, Any]]:
    rc, out, err = runner(["/list"])
    if rc != 0:
        raise RuntimeError(f"powercfg /list failed (exit {rc}): {(err or out).strip()}")
    return parse_powercfg_list(out)


def ensure_presets(
    runner: RunnerFn,
    *,
    dry_run: bool = False,
    reset_existing: bool = False,
) -> dict[str, Any]:
    schemes = get_schemes(runner)
    log: list[str] = []
    results: dict[str, Any] = {}

    base_scheme = find_scheme_for_preset(schemes, "stock") or next(
        (s for s in schemes if s["guid"] == BALANCED_GUID),
        schemes[0] if schemes else None,
    )
    if not base_scheme:
        raise RuntimeError("No base Windows power scheme available to clone")

    for key, spec in PRESETS.items():
        existing = find_scheme_for_preset(schemes, key)
        created = False
        guid = existing["guid"] if existing else ""

        if not existing and spec["create_if_missing"]:
            out = _run_checked(["/duplicatescheme", base_scheme["guid"]], runner, dry_run, log)
            m = re.search(r"([0-9a-fA-F-]{36})", out)
            guid = m.group(1).lower() if m else f"<new-{key}>"
            _run_checked(["/changename", guid, spec["name"]], runner, dry_run, log)
            created = True

        if guid and (created or reset_existing or key == "stock"):
            if key == "stock":
                # Ensure stock Balanced keeps Turbo Boost enabled and no frequency cap.
                _run_checked(
                    ["/setacvalueindex", guid, SUB_PROCESSOR, GUID_PROCFREQMAX, str(spec["default_max_freq_mhz"])],
                    runner,
                    dry_run,
                    log,
                )
                _run_checked(
                    ["/setacvalueindex", guid, SUB_PROCESSOR, GUID_PERFBOOSTMODE, str(spec["boost_mode"])],
                    runner,
                    dry_run,
                    log,
                )
            elif created or reset_existing:
                _run_checked(
                    ["/setacvalueindex", guid, SUB_PROCESSOR, GUID_PROCFREQMAX, str(spec["default_max_freq_mhz"])],
                    runner,
                    dry_run,
                    log,
                )
                _run_checked(
                    ["/setacvalueindex", guid, SUB_PROCESSOR, GUID_PERFBOOSTMODE, str(spec["boost_mode"])],
                    runner,
                    dry_run,
                    log,
                )
                _run_checked(
                    ["/setacvalueindex", guid, SUB_PROCESSOR, GUID_PROCTHROTTLEMIN, "5"],
                    runner,
                    dry_run,
                    log,
                )
                _run_checked(
                    ["/setacvalueindex", guid, SUB_PROCESSOR, GUID_PROCTHROTTLEMAX, "100"],
                    runner,
                    dry_run,
                    log,
                )
                _run_checked(
                    ["/setacvalueindex", guid, SUB_SLEEP, GUID_STANDBYIDLE, str(spec["sleep_sec"])],
                    runner,
                    dry_run,
                    log,
                )
                _run_checked(
                    ["/setacvalueindex", guid, SUB_VIDEO, GUID_VIDEOIDLE, str(spec["display_sec"])],
                    runner,
                    dry_run,
                    log,
                )

        results[key] = {
            "name": spec["name"],
            "guid": guid or None,
            "created": created,
            "default_max_freq_mhz": spec["default_max_freq_mhz"],
            "boost_mode": BOOST_LABELS.get(spec["boost_mode"], str(spec["boost_mode"])),
        }

    # Re-apply active scheme if not dry-run so edits to active scheme take effect immediately.
    if not dry_run:
        active = next((s for s in get_schemes(runner) if s["active"]), None)
        if active:
            _run_checked(["/setactive", active["guid"]], runner, dry_run, log)

    return {"presets": results, "commands": log, "dry_run": dry_run}


def switch_profile(
    target: str,
    runner: RunnerFn,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    log: list[str] = []
    schemes = get_schemes(runner)
    preset_key = match_preset_key(target)
    if preset_key and not find_scheme_for_preset(schemes, preset_key) and PRESETS[preset_key]["create_if_missing"]:
        ensured = ensure_presets(runner, dry_run=dry_run)
        log.extend(ensured["commands"])
        if dry_run:
            return {
                "target": target,
                "preset": preset_key,
                "name": PRESETS[preset_key]["name"],
                "guid": ensured["presets"][preset_key]["guid"],
                "commands": log,
                "dry_run": True,
            }
        schemes = get_schemes(runner)

    scheme = resolve_scheme(schemes, target)
    _run_checked(["/setactive", scheme["guid"]], runner, dry_run, log)

    verified = None
    active_guid = scheme["guid"]
    if not dry_run:
        after = get_schemes(runner)
        active = next((s for s in after if s["active"]), None)
        active_guid = active["guid"] if active else None
        verified = inspect_scheme(scheme["guid"], runner)

    return {
        "target": target,
        "preset": preset_key,
        "name": scheme["name"],
        "guid": scheme["guid"],
        "active_guid": active_guid,
        "verified": verified,
        "commands": log,
        "dry_run": dry_run,
    }


def set_freq_cap(
    mhz: int,
    target: str | None,
    runner: RunnerFn,
    *,
    include_dc: bool = False,
    force: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    if mhz < 0 or mhz > 6000:
        raise ValueError(f"Frequency cap {mhz} MHz out of valid range (0 for unlimited, or 2000-6000 MHz)")
    if 0 < mhz < 2000 and not force:
        raise ValueError(
            f"Refusing frequency cap {mhz} MHz (<2000 MHz) without --force to prevent severe slowdown"
        )

    schemes = get_schemes(runner)
    scheme = resolve_scheme(schemes, target)
    log: list[str] = []
    _run_checked(
        ["/setacvalueindex", scheme["guid"], SUB_PROCESSOR, GUID_PROCFREQMAX, str(mhz)],
        runner,
        dry_run,
        log,
    )
    if include_dc:
        _run_checked(
            ["/setdcvalueindex", scheme["guid"], SUB_PROCESSOR, GUID_PROCFREQMAX, str(mhz)],
            runner,
            dry_run,
            log,
        )
    if scheme["active"]:
        _run_checked(["/setactive", scheme["guid"]], runner, dry_run, log)

    verified = inspect_scheme(scheme["guid"], runner) if not dry_run else None
    return {
        "name": scheme["name"],
        "guid": scheme["guid"],
        "requested_mhz": mhz,
        "include_dc": include_dc,
        "verified": verified,
        "commands": log,
        "dry_run": dry_run,
    }


def set_boost_mode(
    mode: str,
    target: str | None,
    runner: RunnerFn,
    *,
    include_dc: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    raw = mode.strip().lower()
    if raw in BOOST_MODES:
        mode_idx = BOOST_MODES[raw]
    elif raw.isdigit() and int(raw) in BOOST_LABELS:
        mode_idx = int(raw)
    else:
        valid = ", ".join(f"{k} ({v})" for k, v in BOOST_MODES.items())
        raise ValueError(f"Unknown boost mode '{mode}'. Valid: {valid}")

    schemes = get_schemes(runner)
    scheme = resolve_scheme(schemes, target)
    log: list[str] = []
    _run_checked(
        ["/setacvalueindex", scheme["guid"], SUB_PROCESSOR, GUID_PERFBOOSTMODE, str(mode_idx)],
        runner,
        dry_run,
        log,
    )
    if include_dc:
        _run_checked(
            ["/setdcvalueindex", scheme["guid"], SUB_PROCESSOR, GUID_PERFBOOSTMODE, str(mode_idx)],
            runner,
            dry_run,
            log,
        )
    if scheme["active"]:
        _run_checked(["/setactive", scheme["guid"]], runner, dry_run, log)

    verified = inspect_scheme(scheme["guid"], runner) if not dry_run else None
    return {
        "name": scheme["name"],
        "guid": scheme["guid"],
        "requested_boost_mode": mode_idx,
        "requested_boost_label": BOOST_LABELS[mode_idx],
        "verified": verified,
        "commands": log,
        "dry_run": dry_run,
    }


def build_status(runner: RunnerFn, include_all: bool = True) -> dict[str, Any]:
    schemes = get_schemes(runner)
    enriched: list[dict[str, Any]] = []
    active_scheme: dict[str, Any] | None = None

    for s in schemes:
        preset_key = None
        for k in PRESETS:
            found = find_scheme_for_preset([s], k)
            if found:
                preset_key = k
                break
        entry = dict(s)
        entry["preset"] = preset_key
        if include_all or s["active"] or preset_key is not None:
            entry["settings"] = inspect_scheme(s["guid"], runner)
        enriched.append(entry)
        if s["active"]:
            active_scheme = entry

    return {"active": active_scheme, "schemes": enriched}


def _fmt_freq(mhz: int | None) -> str:
    if mhz is None:
        return "?"
    if mhz == 0:
        return "Unlimited"
    return f"{mhz} MHz"


def main(argv: list[str] | None = None, runner: RunnerFn = default_runner) -> int:
    parser = argparse.ArgumentParser(
        prog="power-profile",
        description="Inspect, create, and switch Windows CPU power profiles safely.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List all Windows power schemes with CPU cap & boost state")
    p_list.add_argument("--json", action="store_true", help="Emit JSON output")

    p_status = sub.add_parser("status", help="Show active power scheme details")
    p_status.add_argument("--json", action="store_true", help="Emit JSON output")

    p_ensure = sub.add_parser("ensure", help="Idempotently create missing curated power profiles (e.g. 4.2 GHz)")
    p_ensure.add_argument("--reset", action="store_true", help="Re-apply default preset caps to existing custom schemes")
    p_ensure.add_argument("--dry-run", action="store_true", help="Preview commands without modifying Windows")
    p_ensure.add_argument("--json", action="store_true", help="Emit JSON output")

    p_switch = sub.add_parser("switch", help="Switch active power profile (cool, balanced-cap, perf-4200, stock, or GUID/name)")
    p_switch.add_argument("target", help="Preset key, GUID, or scheme name")
    p_switch.add_argument("--dry-run", action="store_true", help="Preview commands without modifying Windows")
    p_switch.add_argument("--json", action="store_true", help="Emit JSON output")

    p_cap = sub.add_parser("set-cap", help="Set AC max CPU frequency in MHz (0 = unlimited)")
    p_cap.add_argument("mhz", type=int, help="Max CPU frequency in MHz (0 for unlimited, or 2000-6000)")
    p_cap.add_argument("--target", help="Target scheme preset/name/GUID (defaults to active scheme)")
    p_cap.add_argument("--dc", action="store_true", help="Also set DC/battery value")
    p_cap.add_argument("--force", action="store_true", help="Allow caps below 2000 MHz")
    p_cap.add_argument("--dry-run", action="store_true", help="Preview commands without modifying Windows")
    p_cap.add_argument("--json", action="store_true", help="Emit JSON output")

    p_boost = sub.add_parser("set-boost", help="Set CPU performance boost mode")
    p_boost.add_argument("mode", help="disabled|enabled|aggressive|efficient-enabled|efficient-aggressive|0..6")
    p_boost.add_argument("--target", help="Target scheme preset/name/GUID (defaults to active scheme)")
    p_boost.add_argument("--dc", action="store_true", help="Also set DC/battery value")
    p_boost.add_argument("--dry-run", action="store_true", help="Preview commands without modifying Windows")
    p_boost.add_argument("--json", action="store_true", help="Emit JSON output")

    args = parser.parse_args(argv)
    as_json = bool(getattr(args, "json", False))

    try:
        if args.cmd == "list":
            data = build_status(runner, include_all=True)
            if as_json:
                print(json.dumps(data, indent=2))
            else:
                for s in data["schemes"]:
                    mark = "*" if s["active"] else " "
                    preset = f"[{s['preset']}]" if s.get("preset") else ""
                    st = s.get("settings") or {}
                    print(
                        f"{mark} {s['name']:34} {preset:15} cap={_fmt_freq(st.get('ac_max_freq_mhz')):10} "
                        f"boost={st.get('ac_boost_label') or '?':18} ({s['guid']})"
                    )
            return 0

        if args.cmd == "status":
            data = build_status(runner, include_all=False)
            if as_json:
                print(json.dumps(data, indent=2))
            else:
                act = data.get("active") or {}
                st = act.get("settings") or {}
                print(f"Active : {act.get('name')} ({act.get('guid')})")
                print(f"Preset : {act.get('preset') or 'custom'}")
                print(f"AC Cap : {_fmt_freq(st.get('ac_max_freq_mhz'))}")
                print(f"Boost  : {st.get('ac_boost_label')} ({st.get('ac_boost_mode')})")
                print(f"Sleep  : {st.get('ac_sleep_sec')}s | Display off: {st.get('ac_display_off_sec')}s")
            return 0

        if args.cmd == "ensure":
            res = ensure_presets(runner, dry_run=args.dry_run, reset_existing=args.reset)
            if as_json:
                print(json.dumps(res, indent=2))
            else:
                for k, info in res["presets"].items():
                    tag = "CREATED" if info["created"] else "OK"
                    print(f"[{tag}] {k:13} -> {info['name']} ({info['guid']})")
            return 0

        if args.cmd == "switch":
            res = switch_profile(args.target, runner, dry_run=args.dry_run)
            if as_json:
                print(json.dumps(res, indent=2))
            else:
                ver = res.get("verified") or {}
                print(
                    f"Switched to: {res['name']} ({res['guid']}) | "
                    f"AC cap={_fmt_freq(ver.get('ac_max_freq_mhz'))} | boost={ver.get('ac_boost_label')}"
                )
            return 0

        if args.cmd == "set-cap":
            res = set_freq_cap(
                args.mhz,
                args.target,
                runner,
                include_dc=args.dc,
                force=args.force,
                dry_run=args.dry_run,
            )
            if as_json:
                print(json.dumps(res, indent=2))
            else:
                ver = res.get("verified") or {}
                print(
                    f"Updated {res['name']}: requested={_fmt_freq(args.mhz)} | "
                    f"verified={_fmt_freq(ver.get('ac_max_freq_mhz'))}"
                )
            return 0

        if args.cmd == "set-boost":
            res = set_boost_mode(
                args.mode,
                args.target,
                runner,
                include_dc=args.dc,
                dry_run=args.dry_run,
            )
            if as_json:
                print(json.dumps(res, indent=2))
            else:
                ver = res.get("verified") or {}
                print(
                    f"Updated {res['name']}: boost={res['requested_boost_label']} | "
                    f"verified={ver.get('ac_boost_label')}"
                )
            return 0
    except Exception as exc:
        if as_json:
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            sys.stderr.write(f"Error: {exc}\n")
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
