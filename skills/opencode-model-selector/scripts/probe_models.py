#!/usr/bin/env python3
"""Probe every model in the live OpenCode catalog with a tiny message and classify usability.

Classes: ok-free, ok-paid, needs-balance, quota-limited, auth-fail, unavailable,
content-filtered, network, timeout, other-error. Results append to a JSONL file
(resumable: already-probed models are skipped unless --force).

Usage:
  py -3 probe_models.py --out ./model-probe-results.jsonl --jobs 4 --timeout 180
  py -3 probe_models.py --provider openrouter --out ./or-results.jsonl
  py -3 probe_models.py --only google/gemini-4-neon --timeout 240
"""
import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

PROMPT = "Reply with exactly: OK"
COST_RE = re.compile(r'"cost":([0-9]*\.?[0-9]+)')


def get_catalog():
    out = subprocess.run(
        ["opencode", "api", "get", "/api/model"],
        capture_output=True, text=True, check=True, timeout=120,
    ).stdout
    return json.loads(out)["data"]


def classify(flat, exit_code, timed_out=False):
    """Classify one probe's flattened output. Auth patterns outrank balance so a
    401 whose body mentions credits is still auth-fail."""
    low = flat.lower()
    if timed_out:
        return "timeout"
    costs = [float(x) for x in COST_RE.findall(flat)]
    has_error = '"type":"error"' in flat
    if exit_code == 0 and not has_error:
        return "ok-paid" if costs and max(costs) > 0 else "ok-free"
    if any(p in low for p in (
        "provider.auth", "sign-in has expired", "expired or was revoked",
        '"status":401', "authentication fails", "invalid api key",
        "incorrect api key", "unauthorized",
    )):
        return "auth-fail"
    if any(p in low for p in (
        "insufficient", "requires more credits", "402", "balance", "billing",
        "payment required",
    )):
        return "needs-balance"
    if any(p in low for p in ("quota", "429", "rate limit", "rate-limit", "too many requests", "usage limit", "limit reached")):
        return "quota-limited"
    if any(p in low for p in ("content filter", "sensitive_words", "content policy", "content-policy")):
        return "content-filtered"
    if any(p in low for p in ("not found", "404", "403", "forbidden", "no access", "not available", "does not exist", "entitlement")):
        return "unavailable"
    if any(p in low for p in ("timed out", "timeout", "fetch failed", "econn", "socket", "dns", "network")):
        return "network"
    return "other-error"


def probe_one(selector, timeout):
    start = time.time()
    timed_out = False
    exit_code = -1
    raw = ""
    try:
        r = subprocess.run(
            ["opencode", "run", "--format", "json", "--archived", "--model", selector, PROMPT],
            capture_output=True, text=True, timeout=timeout,
        )
        exit_code = r.returncode
        raw = (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        timed_out = True
        raw = ((e.stdout or b"").decode("utf-8", "ignore") if isinstance(e.stdout, bytes) else (e.stdout or "")) \
            + ((e.stderr or b"").decode("utf-8", "ignore") if isinstance(e.stderr, bytes) else (e.stderr or ""))
        raw += " PROBE_TIMEOUT"
    except Exception as e:  # spawn failure etc.
        raw = f"PROBE_EXCEPTION: {e}"
    flat = re.sub(r"\s+", " ", raw).strip()
    costs = [float(x) for x in COST_RE.findall(flat)]
    cls = classify(flat, exit_code, timed_out)
    return {
        "model": selector,
        "class": cls,
        "exit": exit_code,
        "ms": int((time.time() - start) * 1000),
        "cost_max": max(costs) if costs else 0,
        "note": flat[-400:],
    }


def load_done(out_path):
    done = {}
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8", errors="ignore").splitlines():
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
                done[m.strip()] = j
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="model-probe-results.jsonl", help="results JSONL (resumable)")
    ap.add_argument("--timeout", type=int, default=180, help="per-model timeout seconds")
    ap.add_argument("--jobs", type=int, default=4, help="parallel probes")
    ap.add_argument("--provider", help="only probe this providerID")
    ap.add_argument("--only", action="append", default=[], help="only probe this provider/model selector (repeatable)")
    ap.add_argument("--limit", type=int, default=0, help="probe at most N models (smoke test)")
    ap.add_argument("--force", action="store_true", help="reprobe even if present in --out")
    args = ap.parse_args(argv)

    if args.only:
        targets = list(args.only)
    else:
        catalog = get_catalog()
        seen = set()
        targets = []
        for e in catalog:
            sel = f"{e['providerID']}/{e['modelID']}"
            if args.provider and e["providerID"] != args.provider:
                continue
            if sel in seen:
                continue
            seen.add(sel)
            targets.append(sel)
    if args.limit:
        targets = targets[: args.limit]

    out_path = Path(args.out)
    done = {} if args.force else load_done(out_path)
    todo = [t for t in targets if t not in done]
    print(f"targets={len(targets)} already_done={len(done)} to_probe={len(todo)}")
    if not todo:
        print("nothing to probe")
        return 0

    lock = threading.Lock()
    results = []

    def work(sel):
        rec = probe_one(sel, args.timeout)
        with lock:
            with out_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            results.append(rec)
            print(f"[{rec['class']}] {sel} ({rec['ms'] // 1000}s) exit={rec['exit']}", flush=True)
        return rec

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        list(ex.map(work, todo))

    merged = dict(done)
    for r in results:
        merged[r["model"]] = r
    from collections import Counter
    print("\n== summary (this out file) ==")
    print("by class:", dict(Counter(r["class"] for r in merged.values())))
    by_prov = {}
    for sel, r in merged.items():
        by_prov.setdefault(sel.split("/")[0], Counter())[r["class"]] += 1
    for prov in sorted(by_prov):
        print(f"  {prov}: {dict(by_prov[prov])}")
    print("\n== working free ==")
    for sel in sorted(merged):
        if merged[sel]["class"] == "ok-free":
            print(f"  {sel}")
    print("== working paid ==")
    for sel in sorted(merged):
        if merged[sel]["class"] == "ok-paid":
            print(f"  {sel}  cost=${merged[sel].get('cost_max', 0)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
