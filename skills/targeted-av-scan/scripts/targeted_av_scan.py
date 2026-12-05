#!/usr/bin/env python3
"""Targeted Windows Defender executable/script scanner and persistence auditor.

Zero third-party dependencies (Python 3 stdlib only).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from typing import Any, Callable

DEFAULT_EXEC_EXTS = frozenset(
    {
        ".exe",
        ".dll",
        ".msi",
        ".msix",
        ".bat",
        ".cmd",
        ".ps1",
        ".psm1",
        ".vbs",
        ".vbe",
        ".js",
        ".jse",
        ".wsf",
        ".wsh",
        ".scr",
        ".com",
        ".hta",
        ".lnk",
    }
)
ARCHIVE_EXTS = frozenset({".zip", ".rar", ".7z", ".iso"})
SUSPICIOUS_PATH_TOKENS = (
    "\\webcache\\",
    "\\inetcache\\",
    "\\appdata\\local\\temp\\",
    "\\windows\\temp\\",
    "\\users\\public\\",
)
SCRIPT_ENGINE_TOKENS = (
    "cmd.exe",
    "powershell",
    "pwsh",
    "wscript",
    "cscript",
    "mshta",
    "msbuild",
    "rundll32",
    "regsvr32",
)
SCRIPT_ENGINE_RE = re.compile(
    r'(?:^|[\\/\s"])(?:' + "|".join(re.escape(tok) for tok in SCRIPT_ENGINE_TOKENS) + r')(?:\b|$)',
    re.IGNORECASE,
)

RunnerFn = Callable[[list[str], float], tuple[int, str, str]]


def _hidden_subprocess_kwargs() -> dict[str, Any]:
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if flags:
            return {"creationflags": flags}
    return {}


def default_runner(cmd: list[str], timeout_sec: float = 120.0) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
            check=False,
            **_hidden_subprocess_kwargs(),
        )
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return -2, "", f"Timed out after {timeout_sec:.0f}s"
    except OSError as exc:
        return -1, "", str(exc)


def find_mpcmdrun() -> pathlib.Path | None:
    candidates = [
        pathlib.Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        / "Windows Defender"
        / "MpCmdRun.exe",
        pathlib.Path(os.environ.get("ProgramW6432", r"C:\Program Files"))
        / "Windows Defender"
        / "MpCmdRun.exe",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _load_registry_extra_roots(registry_path: pathlib.Path | None = None) -> list[pathlib.Path]:
    reg_file = registry_path or (pathlib.Path.home() / ".local" / "share" / "ecosystem-registry.json")
    if not reg_file.is_file():
        return []
    try:
        reg = json.loads(reg_file.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    raw = ((reg.get("paths") or {}).get("avScanExtraRoots"))
    if isinstance(raw, str) and raw.strip():
        return [pathlib.Path(raw.strip())]
    if isinstance(raw, list):
        return [pathlib.Path(str(item).strip()) for item in raw if str(item).strip()]
    return []


def default_scan_roots(registry_path: pathlib.Path | None = None) -> list[pathlib.Path]:
    home = pathlib.Path.home()
    candidates = [
        *_load_registry_extra_roots(registry_path),
        home / "Downloads",
        pathlib.Path(os.environ.get("TEMP", str(home / "AppData" / "Local" / "Temp"))),
        pathlib.Path(os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local"))) / "Temp",
        pathlib.Path(r"C:\Users\Public"),
    ]
    extra_raw = os.environ.get("TARGETED_AV_EXTRA_ROOTS", "")
    for item in extra_raw.split(os.pathsep):
        cleaned = item.strip()
        if cleaned:
            candidates.append(pathlib.Path(cleaned))
    return deduplicate_paths([p for p in candidates if p.exists()])


def deduplicate_paths(paths: list[pathlib.Path]) -> list[pathlib.Path]:
    resolved: list[pathlib.Path] = []
    seen: set[str] = set()
    for p in paths:
        try:
            rp = p.resolve()
        except OSError:
            rp = p
        key = str(rp).lower() if os.name == "nt" else str(rp)
        if key not in seen:
            seen.add(key)
            resolved.append(rp)

    def _is_child_of(child: pathlib.Path, parent: pathlib.Path) -> bool:
        if os.name == "nt":
            c_parts = tuple(part.lower() for part in child.parts)
            p_parts = tuple(part.lower() for part in parent.parts)
            return len(c_parts) > len(p_parts) and c_parts[: len(p_parts)] == p_parts
        try:
            return child != parent and child.is_relative_to(parent)
        except AttributeError:
            c_parts = child.parts
            p_parts = parent.parts
            return len(c_parts) > len(p_parts) and c_parts[: len(p_parts)] == p_parts

    # Drop child paths already covered by a parent directory in the list.
    out: list[pathlib.Path] = []
    for cand in sorted(resolved, key=lambda x: len(x.parts)):
        if any(
            cand.is_dir() and _is_child_of(cand, parent)
            for parent in out
            if parent.is_dir()
        ):
            continue
        out.append(cand)
    return out


def collect_targets(
    roots: list[pathlib.Path],
    extensions: frozenset[str],
    *,
    max_file_bytes: int | None = 500 * 1024 * 1024,
) -> dict[str, Any]:
    targets: list[dict[str, Any]] = []
    skipped_large: list[dict[str, Any]] = []
    missing_roots: list[str] = []
    walk_errors = 0

    for root in roots:
        if not root.exists():
            missing_roots.append(str(root))
            continue
        if root.is_file():
            try:
                size = root.stat().st_size
            except OSError:
                walk_errors += 1
                continue
            if root.suffix.lower() in extensions:
                if max_file_bytes and size > max_file_bytes:
                    skipped_large.append({"path": str(root), "size_bytes": size})
                else:
                    targets.append({"path": str(root), "size_bytes": size})
            continue

        for dirpath, _, filenames in os.walk(root, onerror=lambda _e: None):
            for fname in filenames:
                fpath = pathlib.Path(dirpath) / fname
                if fpath.suffix.lower() not in extensions:
                    continue
                try:
                    size = fpath.stat().st_size
                except OSError:
                    walk_errors += 1
                    continue
                if max_file_bytes and size > max_file_bytes:
                    skipped_large.append({"path": str(fpath), "size_bytes": size})
                else:
                    targets.append({"path": str(fpath), "size_bytes": size})

    total_bytes = sum(t["size_bytes"] for t in targets)
    return {
        "roots": [str(r) for r in roots],
        "missing_roots": missing_roots,
        "targets": targets,
        "skipped_large": skipped_large,
        "walk_errors": walk_errors,
        "total_bytes": total_bytes,
    }


def classify_mpcmdrun_result(rc: int, stdout: str, stderr: str) -> str:
    combined = f"{stdout}\n{stderr}".lower()
    if rc == 0:
        return "clean"
    if rc == 2 or "found threats" in combined or "threat" in combined and "no threats" not in combined:
        return "threat"
    return "error"


def audit_persistence(runner: RunnerFn = default_runner) -> dict[str, Any]:
    ps_script = r"""
$ErrorActionPreference = 'SilentlyContinue'
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$tasks = Get-ScheduledTask | Where-Object { $_.TaskPath -notlike '\Microsoft\*' -or $_.Settings.Hidden -or ($_.Actions.Execute -match 'cmd|powershell|wscript|cscript|mshta|msbuild') } | ForEach-Object {
    $acts = ($_.Actions | ForEach-Object { "$($_.Execute) $($_.Arguments)".Trim() }) -join ' ; '
    [pscustomobject]@{
        TaskPath = $_.TaskPath
        TaskName = $_.TaskName
        State    = [string]$_.State
        Hidden   = [bool]$_.Settings.Hidden
        Action   = $acts
    }
}
$runEntries = @()
foreach ($hive in @('HKCU:\Software\Microsoft\Windows\CurrentVersion\Run','HKLM:\Software\Microsoft\Windows\CurrentVersion\Run','HKCU:\Software\Microsoft\Windows\CurrentVersion\RunOnce','HKLM:\Software\Microsoft\Windows\CurrentVersion\RunOnce')) {
    $props = Get-ItemProperty $hive
    if ($props) {
        $props.PSObject.Properties | Where-Object { $_.Name -notmatch '^PS(Path|ParentPath|ChildName|Drive|Provider)$' } | ForEach-Object {
            $runEntries += [pscustomobject]@{ Location = $hive; Name = $_.Name; Command = [string]$_.Value }
        }
    }
}
$exclusions = $null
if ($isAdmin) {
    $pref = Get-MpPreference
    $exclusions = [pscustomobject]@{
        ExclusionPath      = @($pref.ExclusionPath)
        ExclusionProcess   = @($pref.ExclusionProcess)
        ExclusionExtension = @($pref.ExclusionExtension)
    }
}
[pscustomobject]@{
    is_admin    = $isAdmin
    tasks       = @($tasks)
    run_entries = @($runEntries)
    exclusions  = $exclusions
} | ConvertTo-Json -Depth 5
"""
    rc, out, err = runner(["powershell", "-NoProfile", "-Command", ps_script], 30.0)
    if rc != 0 or not out.strip():
        return {"error": (err or out or f"PowerShell exited {rc}").strip(), "flagged_tasks": [], "flagged_runs": []}

    data = json.loads(out)
    flagged_tasks: list[dict[str, Any]] = []
    for t in data.get("tasks") or []:
        tpath = str(t.get("TaskPath") or "")
        act = str(t.get("Action") or "")
        act_low = act.lower()
        hidden = bool(t.get("Hidden"))
        is_ms = tpath.lower().startswith("\\microsoft\\")
        reasons: list[str] = []
        if hidden and not is_ms:
            reasons.append("hidden_non_microsoft_task")
        if any(tok in act_low for tok in SUSPICIOUS_PATH_TOKENS):
            reasons.append("suspicious_cache_or_temp_path")
        if not is_ms and SCRIPT_ENGINE_RE.search(act_low):
            reasons.append("non_ms_script_or_interpreter_task")
        if reasons:
            flagged_tasks.append({**t, "reasons": reasons})

    flagged_runs: list[dict[str, Any]] = []
    for r in data.get("run_entries") or []:
        cmd_low = str(r.get("Command") or "").lower()
        if any(tok in cmd_low for tok in SUSPICIOUS_PATH_TOKENS):
            flagged_runs.append({**r, "reasons": ["suspicious_cache_or_temp_path"]})

    return {
        "is_admin": bool(data.get("is_admin")),
        "total_non_ms_or_script_tasks": len(data.get("tasks") or []),
        "flagged_tasks": flagged_tasks,
        "flagged_runs": flagged_runs,
        "exclusions": data.get("exclusions") if data.get("is_admin") else "requires_admin",
    }


def run_scan(
    roots: list[pathlib.Path],
    *,
    include_archives: bool = False,
    include_large: bool = False,
    max_file_mb: int = 500,
    quick_scan: bool = False,
    file_timeout: float = 90.0,
    dry_run: bool = False,
    as_json: bool = False,
    runner: RunnerFn = default_runner,
    mpcmdrun_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    exts = DEFAULT_EXEC_EXTS | (ARCHIVE_EXTS if include_archives else frozenset())
    max_bytes = None if include_large else max(1, max_file_mb) * 1024 * 1024
    collected = collect_targets(roots, exts, max_file_bytes=max_bytes)

    mp = mpcmdrun_path or find_mpcmdrun()
    if not dry_run and mp is None:
        raise RuntimeError("MpCmdRun.exe not found under Program Files\\Windows Defender")

    quick_scan_res: dict[str, Any] | None = None
    if quick_scan:
        if dry_run:
            quick_scan_res = {"status": "dry_run", "command": "MpCmdRun.exe -Scan -ScanType 1"}
        else:
            qrc, qout, qerr = runner([str(mp), "-Scan", "-ScanType", "1"], 600.0)
            quick_scan_res = {
                "status": classify_mpcmdrun_result(qrc, qout, qerr),
                "exit_code": qrc,
                "output": (qout or qerr).strip(),
            }

    targets = collected["targets"]
    threats: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    clean_count = 0
    started = time.monotonic()

    if not dry_run:
        total = len(targets)
        for idx, item in enumerate(targets, 1):
            fpath = item["path"]
            if not as_json and sys.stderr.isatty():
                sys.stderr.write(f"\rScanning {idx}/{total}: {pathlib.Path(fpath).name[:40]:40}")
                sys.stderr.flush()
            rc, out, err = runner([str(mp), "-Scan", "-ScanType", "3", "-File", fpath], file_timeout)
            verdict = classify_mpcmdrun_result(rc, out, err)
            if verdict == "clean":
                clean_count += 1
            elif verdict == "threat":
                threats.append({"path": fpath, "exit_code": rc, "output": (out or err).strip()})
            else:
                errors.append({"path": fpath, "exit_code": rc, "output": (err or out).strip()})
        if not as_json and sys.stderr.isatty():
            sys.stderr.write("\r" + (" " * 68) + "\r")
            sys.stderr.flush()

    elapsed = round(time.monotonic() - started, 2)
    return {
        "dry_run": dry_run,
        "mpcmdrun": str(mp) if mp else None,
        "roots": collected["roots"],
        "missing_roots": collected["missing_roots"],
        "include_archives": include_archives,
        "quick_scan": quick_scan_res,
        "target_count": len(targets),
        "target_mb": round(collected["total_bytes"] / (1024 * 1024), 2),
        "clean_count": clean_count,
        "threats": threats,
        "errors": errors,
        "skipped_large": collected["skipped_large"],
        "walk_errors": collected["walk_errors"],
        "elapsed_sec": elapsed,
    }


def main(argv: list[str] | None = None, runner: RunnerFn = default_runner) -> int:
    parser = argparse.ArgumentParser(
        prog="av-scan",
        description="Targeted Windows Defender executable/script scanner and persistence auditor.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_audit = sub.add_parser("audit", help="Audit hidden/script scheduled tasks, Run keys, and Defender exclusions")
    p_audit.add_argument("--json", action="store_true", help="Emit JSON output")

    p_scan = sub.add_parser("scan", help="Scan only executable/script files in targeted directories")
    p_scan.add_argument("--paths", nargs="+", help="Directories or files to scan (defaults to E:\\Cracked, Downloads, Temp, Public)")
    p_scan.add_argument("--include-programdata", action="store_true", help="Also include C:\\ProgramData")
    p_scan.add_argument("--include-archives", action="store_true", help="Also scan .zip, .rar, .7z, .iso files")
    p_scan.add_argument("--include-large", action="store_true", help="Scan files larger than --max-file-mb")
    p_scan.add_argument("--max-file-mb", type=int, default=500, help="Max single file size in MB (default 500)")
    p_scan.add_argument("--quick-scan", action="store_true", help="Run Defender QuickScan before targeted file scan")
    p_scan.add_argument("--file-timeout", type=float, default=90.0, help="Per-file Defender timeout in seconds")
    p_scan.add_argument("--dry-run", action="store_true", help="Count matching files without scanning")
    p_scan.add_argument("--json", action="store_true", help="Emit JSON output")

    args = parser.parse_args(argv)
    as_json = bool(getattr(args, "json", False))

    try:
        if args.cmd == "audit":
            res = audit_persistence(runner)
            if as_json:
                print(json.dumps(res, indent=2))
            else:
                print(f"Admin: {res.get('is_admin')} | Exclusions: {res.get('exclusions')}")
                print(f"Flagged tasks: {len(res.get('flagged_tasks', []))} | Flagged Run entries: {len(res.get('flagged_runs', []))}")
                for t in res.get("flagged_tasks", []):
                    print(f"  [TASK] {t['TaskPath']}{t['TaskName']} ({','.join(t['reasons'])}) -> {t['Action']}")
                for r in res.get("flagged_runs", []):
                    print(f"  [RUN]  {r['Location']} :: {r['Name']} -> {r['Command']}")
            return 0

        if args.cmd == "scan":
            if args.paths:
                roots = deduplicate_paths([pathlib.Path(p) for p in args.paths])
            else:
                roots = default_scan_roots()
            if args.include_programdata:
                roots = deduplicate_paths([*roots, pathlib.Path(r"C:\ProgramData")])

            res = run_scan(
                roots,
                include_archives=args.include_archives,
                include_large=args.include_large,
                max_file_mb=args.max_file_mb,
                quick_scan=args.quick_scan,
                file_timeout=args.file_timeout,
                dry_run=args.dry_run,
                as_json=as_json,
                runner=runner,
            )
            if as_json:
                print(json.dumps(res, indent=2))
            else:
                mode = "[DRY-RUN] " if res["dry_run"] else ""
                print(
                    f"{mode}Targets: {res['target_count']} file(s) ({res['target_mb']} MB) across {len(res['roots'])} root(s)"
                )
                if not res["dry_run"]:
                    print(
                        f"Clean: {res['clean_count']} | Threats: {len(res['threats'])} | "
                        f"Errors: {len(res['errors'])} | Skipped(>maxMB): {len(res['skipped_large'])} | "
                        f"Elapsed: {res['elapsed_sec']}s"
                    )
                    for t in res["threats"]:
                        print(f"  [THREAT] {t['path']} -> {t['output']}")
                    for e in res["errors"]:
                        print(f"  [ERROR]  {e['path']} (rc={e['exit_code']}) -> {e['output']}")
            if res["threats"] or (res.get("quick_scan") or {}).get("status") == "threat":
                return 2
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
