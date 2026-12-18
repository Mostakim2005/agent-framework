#!/usr/bin/env python3
"""Smart-dedupe the OpenCode model picker from probe results and hide the rest.

Keeps one working copy per model identity (free beats paid, cheaper beats pricier,
standard beats :tee, direct provider beats aggregator), hides every other catalog
model via disabled:true in ~/.config/opencode/opencode.json, backs the config up
first, and writes the hidden list (JSON + MD) next to the config for restore_models.py.

Dry-run by default; pass --apply to write.

Usage:
  py -3 dedupe_models.py --results ./model-probe-results.jsonl
  py -3 dedupe_models.py --results ./model-probe-results.jsonl --apply
  py -3 dedupe_models.py --results ./model-probe-results.jsonl --keep-free-only --apply
"""
import argparse
import datetime
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

AGGREGATORS = ("openrouter", "cloudflare-ai-gateway")


def get_catalog():
    out = subprocess.run(
        ["opencode", "api", "get", "/api/model"],
        capture_output=True, text=True, check=True, timeout=120,
    ).stdout
    return json.loads(out)["data"]


def load_results(path):
    results = {}
    for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            j = json.loads(line)
        except Exception:
            continue
        m = j.get("model")
        if isinstance(m, dict):
            m = m.get("value")
        if isinstance(m, str):
            results[m.strip()] = j
    return results


def identity_key(selector):
    """Same model across providers: last segment, :free/:tee/-free stripped."""
    mid = selector.split("/", 1)[1] if "/" in selector else selector
    base = mid.rsplit("/", 1)[-1]
    for suf in (":free", ":tee", "-free"):
        if base.endswith(suf):
            base = base[: -len(suf)]
    return base


def _winner_rank(entry, row):
    pid, mid = entry["providerID"], entry["modelID"]
    cls = row.get("class", "")
    return (
        0 if cls == "ok-free" else 1,               # free beats paid
        float(row.get("cost_max") or 0),            # cheaper beats pricier
        1 if mid.endswith(":tee") else 0,           # standard beats :tee
        1 if pid in AGGREGATORS else 0,             # direct beats aggregator
        pid, mid,                                   # stable tiebreak
    )


def plan(catalog, results, keep_only_free=False, keep_all_working=False, keep_extra=()):
    """Return (keep_selectors_by_model, hide_entries, keep_entries).

    keep_selectors_by_model: set of 'provider/modelID' that stay visible.
    hide_entries: catalog entries to hide (each hidden via its modelID and id keys).
    """
    keep_extra = set(keep_extra)
    by_identity = {}
    working_entries = []
    for e in catalog:
        sel = f"{e['providerID']}/{e['modelID']}"
        row = results.get(sel) or {}
        cls = row.get("class", "")
        if cls in ("ok-free", "ok-paid") and not (keep_only_free and cls != "ok-free"):
            working_entries.append(e)
            by_identity.setdefault(identity_key(sel), []).append(e)

    keep_model_selectors = set()
    for ident, entries in by_identity.items():
        if keep_all_working or len(entries) == 1:
            winners = entries
        else:
            winners = [min(entries, key=lambda e: _winner_rank(e, results.get(f"{e['providerID']}/{e['modelID']}", {})))]
        for e in winners:
            keep_model_selectors.add(f"{e['providerID']}/{e['modelID']}")
    keep_model_selectors |= keep_extra

    keep_entries, hide_entries = [], []
    for e in catalog:
        sel = f"{e['providerID']}/{e['modelID']}"
        (keep_entries if sel in keep_model_selectors else hide_entries).append(e)
    return keep_model_selectors, hide_entries, keep_entries


def category_for(entry, results, kept_model_selectors):
    sel = f"{entry['providerID']}/{entry['modelID']}"
    cls = (results.get(sel) or {}).get("class", "unknown")
    if cls in ("ok-free", "ok-paid"):
        return "duplicate", "Probe worked but a better copy (free/cheaper/direct) was kept instead."
    detail = {
        "needs-balance": "Probe failed: insufficient credits/balance (HTTP 402).",
        "auth-fail": "Probe failed: authentication (expired sign-in or no valid key).",
        "timeout": "Probe timed out with no response.",
        "quota-limited": "Probe failed: quota/rate limit.",
        "unavailable": "Probe failed: model unavailable from this provider.",
    }.get(cls, f"Probe class: {cls} (see probe results JSONL).")
    return cls, detail


TRIGGERS = {
    "needs-balance": "Top up credits/balance on the provider, then unhide.",
    "auth-fail": "Reconnect the sign-in or add a valid API key, then unhide.",
    "timeout": "Retry a probe later; unhide if it answers.",
    "duplicate": "Optional: unhide only if you prefer this copy.",
}


def apply_plan(cfg_path, catalog, results, keep_model_selectors, hide_entries, date_str):
    cfg_path = Path(cfg_path)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    providers = cfg.setdefault("providers", {})

    def set_disabled(pid, key, value):
        models = providers.setdefault(pid, {}).setdefault("models", {})
        entry = models.get(key)
        if value:
            if not isinstance(entry, dict):
                entry = {}
                models[key] = entry
            entry["disabled"] = True
        elif isinstance(entry, dict) and entry.get("disabled") is True:
            entry.pop("disabled", None)
            if not entry:
                models.pop(key, None)

    hidden = []
    for e in hide_entries:
        pid = e["providerID"]
        keys = sorted({e["modelID"], e["id"]})
        for k in keys:
            set_disabled(pid, k, True)
        cat, detail = category_for(e, results, keep_model_selectors)
        hidden.append({
            "provider": pid,
            "id": e["id"],
            "modelID": e["modelID"],
            "selector": f"{pid}/{e['id']}",
            "category": cat,
            "detail": detail,
            "unhide_when": TRIGGERS.get(cat, TRIGGERS["auth-fail"]),
            "config_keys": keys,
        })
    for e in catalog:
        sel = f"{e['providerID']}/{e['modelID']}"
        if sel in keep_model_selectors:
            for k in {e["modelID"], e["id"]}:
                set_disabled(e["providerID"], k, False)

    backup = cfg_path.with_suffix(f".json.bak-{date_str}-modeldedupe")
    backup.write_bytes(cfg_path.read_bytes())
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    hidden_sorted = sorted(hidden, key=lambda h: (h["provider"], h["selector"]))
    doc = {
        "generated": date_str,
        "purpose": "Models hidden by opencode-model-selector dedupe. Restore with restore_models.py or by removing disabled:true for the config_keys, or restore the .bak backup.",
        "kept_visible": sorted(keep_model_selectors),
        "hidden_count": len(hidden_sorted),
        "hidden": hidden_sorted,
    }
    out_json = cfg_path.parent / f"hidden-models-{date_str}.json"
    out_md = cfg_path.parent / f"hidden-models-{date_str}.md"
    out_json.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        f"# Hidden models ({len(hidden_sorted)}) — saved {date_str}", "",
        "Hidden by probe-tested smart dedupe. Unhide with `restore_models.py`",
        f"(or remove `disabled: true` for the keys in `hidden-models-{date_str}.json`).", "",
        "## Kept visible", *[f"- `{k}`" for k in sorted(keep_model_selectors)], "",
    ]
    by_prov = {}
    for h in hidden_sorted:
        by_prov.setdefault(h["provider"], []).append(h)
    for pid in sorted(by_prov):
        lines.append(f"## {pid} ({len(by_prov[pid])})")
        for h in by_prov[pid]:
            lines.append(f"- `{h['selector']}` — {h['category']}: {h['detail']} Unhide when: {h['unhide_when']}")
        lines.append("")
    out_md.write_text("\n".join(lines), encoding="utf-8")
    return backup, out_json, out_md, hidden_sorted


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--results", required=True, help="probe results JSONL from probe_models.py")
    ap.add_argument("--config", default=str(Path.home() / ".config" / "opencode" / "opencode.json"))
    ap.add_argument("--apply", action="store_true", help="write config (default: dry-run plan only)")
    ap.add_argument("--keep-free-only", action="store_true")
    ap.add_argument("--keep-all-working", action="store_true", help="keep every working model (no dedupe among working)")
    ap.add_argument("--keep", action="append", default=[], help="force-keep provider/model selector (repeatable)")
    args = ap.parse_args(argv)

    catalog = get_catalog()
    results = load_results(args.results)
    keep_sels, hide_entries, keep_entries = plan(
        catalog, results,
        keep_only_free=args.keep_free_only,
        keep_all_working=args.keep_all_working,
        keep_extra=args.keep,
    )
    cats = Counter(category_for(e, results, keep_sels)[0] for e in hide_entries)
    print(f"catalog={len(catalog)} keep={len(keep_entries)} hide={len(hide_entries)}")
    print("keep visible:")
    for s in sorted(keep_sels):
        print(f"  {s}")
    print("hide by category:", dict(cats))

    if not args.apply:
        print("\ndry-run: nothing written. Re-run with --apply to hide.")
        return 0

    date_str = datetime.date.today().isoformat()
    backup, out_json, out_md, hidden = apply_plan(
        args.config, catalog, results, keep_sels, hide_entries, date_str
    )
    print(f"\nbackup: {backup}")
    print(f"hidden list: {out_json}")
    print(f"hidden list: {out_md}")
    try:
        visible = subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=120).stdout.splitlines()
        visible = [v for v in visible if v.strip()]
        print(f"visible now: {len(visible)} (expected {len(keep_entries)})")
    except Exception as e:
        print(f"visible count check failed: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
