#!/usr/bin/env python3
"""Fast, advisory lifecycle checkpoint engine for Agents Framework (boot, track, finish).

Stdlib-only, Windows-safe, never raises, always exits 0 unless --strict is passed.
Supports plain CLI output, --json, and --hook-protocol antigravity (strict protojson).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Any

FW_ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path.home()
LOCAL_APPDATA = pathlib.Path(os.environ.get("LOCALAPPDATA") or (HOME / "AppData" / "Local"))
LOG_DIR = LOCAL_APPDATA / "agent-framework"
LOG_FILE = LOG_DIR / "checkpoint.log"
NIGHTLY_REPORT = LOG_DIR / "nightly-report.json"
REGISTRY_PATH = HOME / ".local" / "share" / "ecosystem-registry.json"
PROJECT_TYPES_PATH = FW_ROOT / "inventory" / "project-types.json"

FORBIDDEN_NAMES = ("HANDOVER.md", ".env")


def _log(cmd: str, repo: str, status: str) -> None:
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(f"{ts} cmd={cmd} repo={repo} status={status}\n")
    except Exception:
        pass


def _run(args: list[str], cwd: pathlib.Path | None = None, timeout: float = 3.0) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()
    except Exception as exc:
        return 1, "", str(exc)


def _git_root_and_dir(start: pathlib.Path) -> tuple[pathlib.Path | None, pathlib.Path | None]:
    rc, out, _ = _run(["git", "rev-parse", "--show-toplevel", "--git-dir"], cwd=start, timeout=2.0)
    if rc != 0 or not out:
        return None, None
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if len(lines) < 2:
        return None, None
    root = pathlib.Path(lines[0]).resolve()
    gdir = pathlib.Path(lines[1])
    if not gdir.is_absolute():
        gdir = (start / gdir).resolve()
    return root, gdir


def _is_framework_repo(repo_root: pathlib.Path) -> bool:
    return repo_root.name.lower() == ".agent-framework" or repo_root.resolve() == FW_ROOT.resolve()


def _ensure_git_exclude(git_dir: pathlib.Path) -> None:
    try:
        exclude = git_dir / "info" / "exclude"
        exclude.parent.mkdir(parents=True, exist_ok=True)
        existing = exclude.read_text(encoding="utf-8", errors="ignore") if exclude.is_file() else ""
        lines = [ln.strip() for ln in existing.splitlines()]
        additions = [entry for entry in (".gitnexus/", ".serena/") if entry not in lines]
        if additions:
            sep = "" if (not existing or existing.endswith("\n")) else "\n"
            exclude.write_text(existing + sep + "\n".join(additions) + "\n", encoding="utf-8")
    except Exception:
        pass


def _load_json_safe(path: pathlib.Path) -> dict[str, Any]:
    try:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return {}


def _find_registry_entry(repo_root: pathlib.Path) -> tuple[str | None, dict[str, Any] | None]:
    reg = _load_json_safe(REGISTRY_PATH)
    target = str(repo_root.resolve()).lower().rstrip("\\/")
    for sec_val in reg.values():
        if not isinstance(sec_val, dict):
            continue
        for key, item in sec_val.items():
            if isinstance(item, dict) and item.get("repo"):
                cand = str(pathlib.Path(str(item["repo"])).resolve()).lower().rstrip("\\/")
                if cand == target:
                    return key, item
    return None, None


def _is_forbidden_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    base = norm.rsplit("/", 1)[-1]
    if base in FORBIDDEN_NAMES or base.startswith(".env.") or (base.startswith("TEMP_") and base.endswith(".md")):
        return True
    return False


def _checkpoint_dir(git_dir: pathlib.Path) -> pathlib.Path:
    cdir = git_dir / "agent-checkpoint"
    cdir.mkdir(parents=True, exist_ok=True)
    return cdir


def cmd_boot(repo_path: pathlib.Path) -> dict[str, Any]:
    root, gdir = _git_root_and_dir(repo_path)
    if root is None or gdir is None:
        _log("boot", str(repo_path), "non-git")
        return {"ok": True, "git": False, "lines": [f"[checkpoint boot] non-git directory: {repo_path}"]}

    items: list[str] = []
    rc_b, branch, _ = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, timeout=1.5)
    rc_s, status_out, _ = _run(["git", "status", "--porcelain"], cwd=root, timeout=1.5)
    dirty_cnt = len([ln for ln in status_out.splitlines() if ln.strip()]) if rc_s == 0 else 0
    items.append(f"[checkpoint boot] {root.name} ({branch if rc_b == 0 else '?'}, {dirty_cnt} dirty)")

    temp_syncs = sorted(root.glob("TEMP_SYNC_*.md"))
    if temp_syncs:
        names = ", ".join(p.name for p in temp_syncs[:3])
        items.append(f"- Inbox note(s) found ({names}): run repo-sync Inbox Mode.")

    if not _is_framework_repo(root):
        _ensure_git_exclude(gdir)
        gn_dir = root / ".gitnexus"
        gn_bin = shutil.which("gitnexus")
        needs_analyze = not gn_dir.is_dir()
        if not needs_analyze and gn_bin:
            rc_h, head_sha, _ = _run(["git", "rev-parse", "HEAD"], cwd=root, timeout=1.5)
            rc_gn, gn_out, _ = _run([gn_bin, "status"], cwd=root, timeout=2.0)
            if rc_h == 0 and head_sha and rc_gn == 0 and head_sha[:7] not in gn_out:
                needs_analyze = True
        if needs_analyze and gn_bin:
            try:
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
                subprocess.Popen(
                    [gn_bin, "analyze", str(root)],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=flags,
                )
                items.append("- GitNexus index missing/stale: spawned background `gitnexus analyze`.")
            except Exception:
                items.append("- GitNexus index missing/stale: run `gitnexus analyze`.")
        elif not gn_dir.is_dir():
            items.append("- GitNexus index missing: run `gitnexus analyze`.")

        if not (root / ".serena" / "project.yml").is_file():
            items.append("- Serena not activated: call Serena `activate_project`.")

        reg_id, reg_item = _find_registry_entry(root)
        if not reg_id:
            items.append("- Repo not in ecosystem-registry.json: register via `ecosystem` skill.")
        elif reg_item and reg_item.get("projectTypes"):
            pt_data = _load_json_safe(PROJECT_TYPES_PATH).get("types") or {}
            missing_sk: list[str] = []
            for pt in reg_item.get("projectTypes") or []:
                for sk in (pt_data.get(pt) or {}).get("skills") or []:
                    if not (root / ".agents" / "skills" / sk / "SKILL.md").is_file():
                        missing_sk.append(sk)
            if missing_sk:
                items.append(f"- Missing project-type skill(s) ({', '.join(missing_sk)}): run sync-all.ps1.")

    nightly = _load_json_safe(NIGHTLY_REPORT)
    if nightly and nightly.get("failures"):
        items.append(f"- Nightly report has {len(nightly['failures'])} failure(s): inspect {NIGHTLY_REPORT}.")

    lines = items[:15]
    _log("boot", str(root), f"items={len(lines)}")
    return {"ok": True, "git": True, "repo": str(root), "lines": lines}


def cmd_track(repo_path: pathlib.Path, paths: list[str]) -> dict[str, Any]:
    root, gdir = _git_root_and_dir(repo_path)
    if root is None or gdir is None or not paths:
        _log("track", str(repo_path), "noop")
        return {"ok": True, "tracked": 0}
    cdir = _checkpoint_dir(gdir)
    dirty_file = cdir / "dirty.txt"
    existing = set(dirty_file.read_text(encoding="utf-8", errors="ignore").splitlines()) if dirty_file.is_file() else set()
    added = 0
    for raw in paths:
        if not raw:
            continue
        try:
            p = pathlib.Path(raw)
            rel = p.resolve().relative_to(root).as_posix() if p.is_absolute() else raw.replace("\\", "/")
        except Exception:
            rel = raw.replace("\\", "/")
        if rel not in existing:
            existing.add(rel)
            added += 1
    dirty_file.write_text("\n".join(sorted(existing)) + ("\n" if existing else ""), encoding="utf-8")
    _log("track", str(root), f"added={added}")
    return {"ok": True, "tracked": added, "total": len(existing)}


def cmd_finish(repo_path: pathlib.Path, ack: bool = False) -> dict[str, Any]:
    root, gdir = _git_root_and_dir(repo_path)
    if root is None or gdir is None:
        _log("finish", str(repo_path), "non-git")
        return {"ok": True, "git": False, "actionable": False, "lines": []}

    cdir = _checkpoint_dir(gdir)
    dirty_file = cdir / "dirty.txt"
    tracked = set(dirty_file.read_text(encoding="utf-8", errors="ignore").splitlines()) if dirty_file.is_file() else set()
    rc_d, diff_out, _ = _run(["git", "diff", "--name-only", "HEAD"], cwd=root, timeout=2.0)
    rc_u, untracked_out, _ = _run(["git", "ls-files", "--others", "--exclude-standard"], cwd=root, timeout=2.0)
    changed = sorted(
        tracked
        | ({ln.strip() for ln in diff_out.splitlines() if ln.strip()} if rc_d == 0 else set())
        | ({ln.strip() for ln in untracked_out.splitlines() if ln.strip()} if rc_u == 0 else set())
    )

    if ack and dirty_file.is_file():
        dirty_file.unlink(missing_ok=True)

    if not changed:
        _log("finish", str(root), "clean")
        return {"ok": True, "git": True, "actionable": False, "changed": [], "lines": ["[checkpoint finish] Clean working tree."]}

    checklist: list[str] = []
    forbidden = [p for p in changed if _is_forbidden_path(p)]
    if forbidden:
        checklist.append(f"Forbidden/disposable file(s) present: {', '.join(forbidden[:5])} (do not commit).")

    docs_update = FW_ROOT / "skills" / "repo-sync" / "scripts" / "docs_update.py"
    if docs_update.is_file():
        rc_du, du_out, _ = _run(
            [sys.executable, str(docs_update), "--repo", str(root), "--phase", "pre", "--no-gitnexus", "--json"],
            cwd=root,
            timeout=5.0,
        )
        if rc_du == 0 and du_out:
            try:
                du_obj = json.loads(du_out)
                locs = (((du_obj.get("pre") or {}).get("impact") or {}).get("affected_locations")) or []
                if locs:
                    sample = ", ".join(f"{l.get('doc_id')}::{l.get('heading')}" for l in locs[:3])
                    checklist.append(f"Doc impact ({len(locs)} location(s)): {sample} -> run repo-sync Fast Mode.")
            except Exception:
                pass

    touches_contract = any(
        any(tok in p.replace("\\", "/").lower() for tok in ("contracts/", "initiatives/", "ecosystem-registry.json", "libraries.json"))
        for p in changed
    )
    if touches_contract:
        eco_doc = FW_ROOT / "skills" / "ecosystem" / "scripts" / "ecosystem_doctor.py"
        if eco_doc.is_file():
            rc_ed, ed_out, _ = _run([sys.executable, str(eco_doc), "--contract", "--json"], cwd=root, timeout=5.0)
            if rc_ed != 0:
                checklist.append("Contract/initiative files changed and ecosystem_doctor --contract reported drift.")
            else:
                checklist.append("Contract/initiative files changed: verified via ecosystem_doctor --contract.")

    code_changed = any(not p.lower().endswith(".md") for p in changed)
    if code_changed and not _is_framework_repo(root):
        checklist.append("Code modified: run GitNexus `detect_changes` and project tests before claiming done.")

    lines = [f"[checkpoint finish] {len(changed)} changed file(s):"] + [f"{i + 1}. {c}" for i, c in enumerate(checklist[:12])]
    _log("finish", str(root), f"changed={len(changed)} items={len(checklist)}")
    return {
        "ok": True,
        "git": True,
        "repo": str(root),
        "actionable": bool(checklist),
        "changed": changed,
        "lines": lines[:15],
        "hash": hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16],
    }


def _read_hook_stdin() -> dict[str, Any]:
    try:
        if not sys.stdin.isatty():
            raw = sys.stdin.read().strip()
            if raw:
                obj = json.loads(raw)
                return obj if isinstance(obj, dict) else {}
    except Exception:
        pass
    return {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agents Framework lifecycle checkpoint engine.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    for name in ("boot", "track", "finish"):
        p = sub.add_parser(name)
        p.add_argument("--repo", default=".", help="Target repository path")
        p.add_argument("--json", action="store_true", help="Emit JSON output")
        p.add_argument("--hook-protocol", choices=["antigravity"], default=None, help="Emit strict host hook JSON")
        p.add_argument("--strict", action="store_true", help="Exit non-zero on actionable items")
        if name == "track":
            p.add_argument("paths", nargs="*", help="Edited file paths to track")
        if name == "finish":
            p.add_argument("--ack", action="store_true", help="Clear dirty.txt after reporting")

    args = parser.parse_args(argv)
    payload = _read_hook_stdin() if args.hook_protocol else {}

    repo_str = args.repo
    if payload:
        cwd_val = payload.get("cwd")
        ws_paths = payload.get("workspacePaths")
        if isinstance(cwd_val, str) and cwd_val.strip():
            repo_str = cwd_val
        elif isinstance(ws_paths, list) and ws_paths and isinstance(ws_paths[0], str):
            repo_str = ws_paths[0]
    repo_path = pathlib.Path(repo_str).resolve()

    try:
        if args.cmd == "boot":
            res = cmd_boot(repo_path)
            if args.hook_protocol == "antigravity":
                msg = "\n".join(res.get("lines") or [])
                out = {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]} if msg else {}
                print(json.dumps(out))
                return 0
        elif args.cmd == "track":
            paths = list(getattr(args, "paths", []) or [])
            if payload:
                tc_args = (payload.get("toolCall") or {}).get("args") or {}
                for k in ("Path", "TargetFile", "path", "filePath"):
                    if isinstance(tc_args.get(k), str) and tc_args[k].strip():
                        paths.append(tc_args[k].strip())
            res = cmd_track(repo_path, paths)
            if args.hook_protocol == "antigravity":
                print("{}")
                return 0
        else:
            if args.hook_protocol == "antigravity":
                if payload.get("continuationActive") or payload.get("terminationReason") not in (None, "", "NO_TOOL_CALL"):
                    print(json.dumps({"decision": "stop"}))
                    return 0
            res = cmd_finish(repo_path, ack=bool(getattr(args, "ack", False)))
            if args.hook_protocol == "antigravity":
                if not res.get("actionable"):
                    print(json.dumps({"decision": "stop"}))
                    return 0
                root, gdir = _git_root_and_dir(repo_path)
                if gdir is not None:
                    hfile = _checkpoint_dir(gdir) / "last_stop_hash.txt"
                    prev_h = hfile.read_text(encoding="utf-8", errors="ignore").strip() if hfile.is_file() else ""
                    cur_h = str(res.get("hash") or "")
                    if cur_h and cur_h == prev_h:
                        print(json.dumps({"decision": "stop"}))
                        return 0
                    hfile.write_text(cur_h, encoding="utf-8")
                print(json.dumps({"decision": "continue", "reason": "\n".join(res.get("lines") or [])}))
                return 0

        if args.json:
            print(json.dumps(res, indent=2))
        else:
            for ln in res.get("lines") or []:
                print(ln)
        if args.strict and res.get("actionable"):
            return 1
        return 0
    except Exception as exc:
        _log(args.cmd, str(repo_path), f"error:{exc}")
        if args.hook_protocol == "antigravity":
            print(json.dumps({"decision": "stop"}) if args.cmd == "finish" else "{}")
        return 1 if args.strict else 0


if __name__ == "__main__":
    raise SystemExit(main())
