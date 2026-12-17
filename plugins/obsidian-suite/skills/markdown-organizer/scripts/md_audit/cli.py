from __future__ import annotations

import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve()
_ECO_CANDIDATES = [p / "skills" / "ecosystem" / "scripts" for p in _HERE.parents] + [
    _HERE.parents[3] / "ecosystem" / "scripts",
    pathlib.Path.home() / ".agent-framework" / "skills" / "ecosystem" / "scripts",
]
for _cand in _ECO_CANDIDATES:
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break

from ecosystem_common import ensure_obsidian_running  # noqa: E402
from .parser import *  # noqa: E402, F403
from .analyzer import *  # noqa: E402, F403
from .verifier import *  # noqa: E402, F403

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit, scan duplicates/syntax, estimate tokens, and verify lossless Markdown & Obsidian edits."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="Scan a Markdown file for stats, syntax issues, duplicates, and Obsidian anchors.")
    p_scan.add_argument("file", help="Path to Markdown file")
    p_scan.add_argument("--backup", action="store_true", help="Always create .bak before editing")
    p_scan.add_argument("--auto-backup", action="store_true", help="Create .bak automatically if file exceeds threshold")
    p_scan.add_argument("--backup-dir", help="Store .bak outside the vault directory (avoids Obsidian Sync clutter)")
    p_scan.add_argument("--vault", help="Optional Obsidian vault root to detect incoming #Heading and ^block-id backlinks")
    p_scan.add_argument("--threshold-lines", type=int, default=300)
    p_scan.add_argument("--threshold-bytes", type=int, default=15360)
    p_scan.add_argument("--json", action="store_true", help="Emit JSON output")

    p_ver = sub.add_parser("verify", help="Verify edited file preserved all data and Obsidian anchors from original/.bak.")
    p_ver.add_argument("original", help="Original or .bak Markdown file path")
    p_ver.add_argument("edited", help="Edited Markdown file path")
    p_ver.add_argument("--cleanup-bak", action="store_true", help="Delete .bak ONLY if lossless verification passes")
    p_ver.add_argument("--allow-drop", action="store_true", help="Allow missing items (only when user requested trimming)")
    p_ver.add_argument("--mode", choices=["auto", "catalog", "note"], default="auto", help="Entity strictness: catalog fails on missing bold entries; note warns only")
    p_ver.add_argument("--vault", help="Optional Obsidian vault root to verify incoming #Heading and ^block-id anchors remain valid")
    p_ver.add_argument("--json", action="store_true", help="Emit JSON output")

    p_vscan = sub.add_parser("vault-scan", help="Scan an Obsidian vault folder with a live ASCII progress bar.")
    p_vscan.add_argument("vault", help="Path to Obsidian vault directory")
    p_vscan.add_argument("--top", type=int, default=25, help="Show top N candidate files")
    p_vscan.add_argument("--exclude", action="append", default=[], help="Extra directory names to skip")
    p_vscan.add_argument("--ensure-obsidian", action="store_true", help="Launch Obsidian if closed so native rename/link updates are ready")
    p_vscan.add_argument("--json", action="store_true", help="Emit JSON output")

    p_obs = sub.add_parser("ensure-obsidian", help="Check if Obsidian (and Agent Manager bridge) is running, and launch it if needed.")
    p_obs.add_argument("--vault-name", help="Optional vault name to focus/open via obsidian:// URI")
    p_obs.add_argument("--port", type=int, default=27125, help="Obsidian Agent Manager bridge port (default 27125)")
    p_obs.add_argument("--wait", type=int, default=15, help="Seconds to wait for bridge readiness after launch")
    p_obs.add_argument("--no-launch", action="store_true", help="Check status only without launching Obsidian")
    p_obs.add_argument("--obsidian-exe", help="Explicit path to Obsidian executable")
    p_obs.add_argument("--json", action="store_true", help="Emit JSON output")

    args = parser.parse_args()

    if args.cmd == "scan":
        target = pathlib.Path(args.file)
        if not target.is_file():
            print(f"File not found: {target}", file=sys.stderr)
            return 2
        text, has_bom = read_utf8_no_bom(target)
        raw_bytes = target.stat().st_size
        stats = compute_stats(text, raw_bytes, has_bom)
        analysis = analyze_markdown(text)

        bak_created = False
        bak_dir = pathlib.Path(args.backup_dir) if args.backup_dir else None
        bak_path = resolve_backup_path(target, bak_dir)
        should_bak = args.backup or (
            args.auto_backup
            and (stats["lines"] > args.threshold_lines or raw_bytes > args.threshold_bytes)
        )
        if should_bak:
            shutil.copy2(target, bak_path)
            bak_created = True

        backlinks = scan_incoming_backlinks(pathlib.Path(args.vault), target) if args.vault else None

        result = {
            "file": str(target),
            "stats": stats,
            "backup": {"created": bak_created, "path": str(bak_path) if bak_created else None},
            "backlinks": backlinks,
            **analysis,
        }
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"File: {target}")
            print(
                f"Stats: {stats['lines']} lines | {stats['chars']} chars | {stats['words']} words | "
                f"~{stats['tokens_bpe_est']}-{stats['tokens_dense_md']} est tokens"
            )
            print(f"Syntax issues: {len(analysis['syntax_issues'])}")
            dups = analysis["duplicates"]
            print(
                f"Duplicates: {len(dups['repeated_headings'])} headings, "
                f"{len(dups['repeated_urls'])} URLs, {len(dups['repeated_lines'])} long lines, "
                f"{len(dups['version_markers'])} version headers, {len(dups['ai_filler_hits'])} AI filler lines"
            )
            if backlinks:
                print(
                    f"Incoming backlinks: {backlinks['total_incoming_links']} across {len(backlinks['referencing_files'])} files "
                    f"({len(backlinks['referenced_headings'])} #headings, {len(backlinks['referenced_block_ids'])} ^block-ids)"
                )
            if bak_created:
                print(f"Backup created: {bak_path}")
        return 0

    if args.cmd == "verify":
        orig = pathlib.Path(args.original)
        edited = pathlib.Path(args.edited)
        if not orig.is_file() or not edited.is_file():
            print("Original or edited file not found.", file=sys.stderr)
            return 2
        v_root = pathlib.Path(args.vault) if args.vault else None
        result = verify_lossless(orig, edited, args.cleanup_bak, args.allow_drop, args.mode, v_root)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            status = "PASSED" if result["passed"] else "FAILED"
            print(f"Lossless Audit ({result['mode_used']}): {status}")
            print(
                f"Before -> After: {result['before']['lines']} -> {result['after']['lines']} lines | "
                f"{result['before']['chars']} -> {result['after']['chars']} chars "
                f"(-{result['delta']['chars_reduction_pct']}%) | "
                f"~{result['before']['tokens_bpe_est']} -> ~{result['after']['tokens_bpe_est']} est tokens"
            )
            if result["failure_categories"]:
                print(f"Failures: {', '.join(result['failure_categories'])}")
                for k, vals in result["missing"].items():
                    if vals:
                        print(f"  missing_{k} ({len(vals)}): {vals[:10]}")
            print(f"Backup action: {result['backup']['action']}")
        return 0 if result["passed"] else 1

    if args.cmd == "vault-scan":
        vpath = pathlib.Path(args.vault)
        if args.ensure_obsidian:
            obs = ensure_obsidian_running(vault_name=vpath.name)
            if not args.json:
                print(f"Obsidian status: {obs['status']} (bridge_ready={obs['bridge_ready']}, vault={obs['active_vault']})")
        excludes = DEFAULT_VAULT_EXCLUDES | set(args.exclude)
        return cmd_vault_scan(vpath, excludes, args.top, args.json)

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
