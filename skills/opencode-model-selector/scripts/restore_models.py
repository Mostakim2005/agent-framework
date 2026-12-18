#!/usr/bin/env python3
"""Unhide models saved by dedupe_models.py (hidden-models-<date>.json next to the config).

Select by --provider, --category, --selector (repeatable), or --all. Removes
disabled:true only for the config keys recorded for the selected entries.
Backs up the config before writing. Dry-run with --dry-run.

Usage:
  py -3 restore_models.py --provider openrouter
  py -3 restore_models.py --category auth-fail --dry-run
  py -3 restore_models.py --selector openai/gpt-6-luna
  py -3 restore_models.py --all
"""
import argparse
import datetime
import glob
import json
import subprocess
import sys
from pathlib import Path


def find_hidden_list(explicit, config_dir):
    if explicit:
        return Path(explicit)
    candidates = sorted(glob.glob(str(Path(config_dir) / "hidden-models-*.json")))
    if not candidates:
        print(f"no hidden-models-*.json found in {config_dir}", file=sys.stderr)
        sys.exit(1)
    return Path(candidates[-1])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(Path.home() / ".config" / "opencode" / "opencode.json"))
    ap.add_argument("--list", help="hidden list JSON path (default: newest hidden-models-*.json next to config)")
    ap.add_argument("--provider")
    ap.add_argument("--category")
    ap.add_argument("--selector", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    cfg_path = Path(args.config)
    hidden_path = find_hidden_list(args.list, cfg_path.parent)
    doc = json.loads(hidden_path.read_text(encoding="utf-8"))
    entries = doc.get("hidden", [])

    def selected(h):
        if args.all:
            return True
        if args.provider and h["provider"] != args.provider:
            return False
        if args.category and h["category"] != args.category:
            return False
        if args.selector and h.get("selector") not in args.selector and f"{h.get('provider')}/{h.get('modelID')}" not in args.selector:
            return False
        return bool(args.provider or args.category or args.selector)

    chosen = [h for h in entries if selected(h)]
    if not chosen:
        print("no hidden entries match the selection")
        return 0
    print(f"restoring {len(chosen)} of {len(entries)} hidden models from {hidden_path.name}:")
    for h in chosen:
        print(f"  {h['selector']} ({h['category']})")

    if args.dry_run:
        print("dry-run: config unchanged")
        return 0

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    providers = cfg.get("providers") or {}
    removed = 0
    for h in chosen:
        models = (providers.get(h["provider"]) or {}).get("models") or {}
        keys = h.get("config_keys") or ([h["config_key"]] if h.get("config_key") else [h.get("modelID"), h.get("id")])
        for key in keys:
            entry = models.get(key)
            if isinstance(entry, dict) and entry.get("disabled") is True:
                entry.pop("disabled", None)
                removed += 1
                if not entry:
                    models.pop(key, None)
    date_str = datetime.date.today().isoformat()
    backup = cfg_path.with_suffix(f".json.bak-{date_str}-modelrestore")
    backup.write_bytes(cfg_path.read_bytes())
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"backup: {backup}")
    print(f"removed disabled from {removed} config keys")
    try:
        visible = subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=120).stdout.splitlines()
        print(f"visible now: {len([v for v in visible if v.strip()])}")
    except Exception as e:
        print(f"visible count check failed: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
