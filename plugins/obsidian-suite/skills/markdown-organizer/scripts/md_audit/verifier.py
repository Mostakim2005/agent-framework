from __future__ import annotations

from .parser import *
from .analyzer import *

def verify_lossless(
    orig_path: pathlib.Path,
    edited_path: pathlib.Path,
    cleanup_bak: bool,
    allow_drop: bool,
    mode: str,
    vault_root: pathlib.Path | None,
) -> dict[str, Any]:
    orig_text, orig_bom = read_utf8_no_bom(orig_path)
    edit_text, edit_bom = read_utf8_no_bom(edited_path)

    orig_stats = compute_stats(orig_text, orig_path.stat().st_size, orig_bom)
    edit_stats = compute_stats(edit_text, edited_path.stat().st_size, edit_bom)

    orig_sets = extract_preservation_sets(orig_text)
    edit_sets = extract_preservation_sets(edit_text)
    edit_analysis = analyze_markdown(edit_text)

    edit_text_lower = edit_text.lower()
    edit_url_set = set(edit_sets["urls"])
    edit_wikilink_set = set(edit_sets["wikilinks"])
    edit_fm_set = set(edit_sets["frontmatter_keys"])
    edit_block_set = set(edit_sets["block_ids"])
    edit_dv_set = set(edit_sets["dataview_fields"])
    edit_plugin_set = set(edit_sets["plugin_blocks"])
    edit_heading_set = set(edit_sets["headings_norm"])

    missing_urls = [u for u in orig_sets["urls"] if u not in edit_url_set]
    missing_wikilinks = [w for w in orig_sets["wikilinks"] if w not in edit_wikilink_set]
    missing_fm_keys = [k for k in orig_sets["frontmatter_keys"] if k not in edit_fm_set]
    missing_block_ids = [b for b in orig_sets["block_ids"] if b not in edit_block_set]
    missing_dataview_fields = [f for f in orig_sets["dataview_fields"] if f not in edit_dv_set]
    missing_plugin_blocks = [
        {"lang": lang, "sha256_12": h}
        for (lang, h) in orig_sets["plugin_blocks"]
        if (lang, h) not in edit_plugin_set
    ]
    missing_comments = [c for c in orig_sets["comments"] if c not in edit_text]

    missing_callouts = [
        k
        for k, cnt in orig_sets["callout_headers"].items()
        if edit_sets["callout_headers"].get(k, 0) < cnt
    ]

    task_mismatch = {}
    for sym, cnt in orig_sets["task_counts"].items():
        after_cnt = edit_sets["task_counts"].get(sym, 0)
        if after_cnt != cnt:
            task_mismatch[sym] = {"before": cnt, "after": after_cnt}

    missing_code_ids = [cid for cid in orig_sets["code_ids"] if cid.lower() not in edit_text_lower]
    missing_prices = [p for p in orig_sets["prices"] if p not in edit_text]

    missing_catalog_entities = [
        ent for ent in orig_sets["catalog_entities"] if ent.lower() not in edit_text_lower
    ]
    missing_inline_bold = [
        ent for ent in orig_sets["inline_bold"] if ent.lower() not in edit_text_lower
    ]

    # Mode determines whether catalog/inline bold entities are blocking
    effective_mode = mode
    if mode == "auto":
        effective_mode = "catalog" if len(orig_sets["catalog_entities"]) >= len(orig_sets["inline_bold"]) else "note"

    # Incoming vault anchor verification
    broken_incoming_headings: list[str] = []
    broken_incoming_block_ids: list[str] = []
    backlinks_info: dict[str, Any] | None = None
    if vault_root is not None:
        backlinks_info = scan_incoming_backlinks(vault_root, edited_path)
        for h in backlinks_info["referenced_headings"]:
            if h not in edit_heading_set:
                broken_incoming_headings.append(h)
        for bid in backlinks_info["referenced_block_ids"]:
            if bid not in edit_block_set:
                broken_incoming_block_ids.append(bid)

    critical_syntax = [
        issue
        for issue in edit_analysis["syntax_issues"]
        if issue["type"] in {"unclosed_code_fence", "unclosed_frontmatter", "unclosed_obsidian_comment", "ragged_table_row"}
    ]

    failures: list[str] = []
    if missing_urls:
        failures.append("missing_urls")
    if missing_wikilinks:
        failures.append("missing_wikilinks")
    if missing_fm_keys:
        failures.append("missing_frontmatter_keys")
    if missing_block_ids:
        failures.append("missing_block_ids")
    if missing_dataview_fields:
        failures.append("missing_dataview_fields")
    if missing_plugin_blocks:
        failures.append("modified_plugin_blocks")
    if missing_comments:
        failures.append("missing_obsidian_comments")
    if missing_callouts:
        failures.append("missing_callouts")
    if task_mismatch:
        failures.append("task_status_mismatch")
    if missing_code_ids:
        failures.append("missing_code_ids")
    if missing_prices:
        failures.append("missing_prices")
    if effective_mode == "catalog" and missing_catalog_entities:
        failures.append("missing_catalog_entities")
    if broken_incoming_headings:
        failures.append("broken_incoming_heading_links")
    if broken_incoming_block_ids:
        failures.append("broken_incoming_block_links")
    if critical_syntax:
        failures.append("critical_syntax_issues")
    if edit_bom:
        failures.append("utf8_bom_present")

    passed = (len(failures) == 0) or allow_drop

    bak_deleted = False
    bak_action = "kept"
    if cleanup_bak:
        if orig_path.resolve() == edited_path.resolve():
            bak_action = "skipped_same_path"
        elif not orig_path.name.endswith(".bak"):
            bak_action = "skipped_not_bak_suffix"
        elif passed:
            orig_path.unlink()
            bak_deleted = True
            bak_action = "deleted_after_pass"
        else:
            bak_action = "blocked_audit_failed"

    char_saved = orig_stats["chars"] - edit_stats["chars"]
    char_pct = round((char_saved / orig_stats["chars"]) * 100, 1) if orig_stats["chars"] else 0.0

    return {
        "passed": passed,
        "mode_used": effective_mode,
        "allow_drop": allow_drop,
        "failure_categories": failures,
        "before": orig_stats,
        "after": edit_stats,
        "delta": {
            "lines_saved": orig_stats["lines"] - edit_stats["lines"],
            "chars_saved": char_saved,
            "chars_reduction_pct": char_pct,
            "est_bpe_tokens_saved": orig_stats["tokens_bpe_est"] - edit_stats["tokens_bpe_est"],
        },
        "missing": {
            "urls": missing_urls,
            "wikilinks": missing_wikilinks,
            "frontmatter_keys": missing_fm_keys,
            "block_ids": missing_block_ids,
            "dataview_fields": missing_dataview_fields,
            "plugin_blocks": missing_plugin_blocks,
            "comments": [c[:60] for c in missing_comments],
            "callouts": missing_callouts,
            "task_status_mismatch": task_mismatch,
            "code_ids": missing_code_ids,
            "prices": missing_prices,
            "catalog_entities": missing_catalog_entities,
            "broken_incoming_headings": broken_incoming_headings,
            "broken_incoming_block_ids": broken_incoming_block_ids,
        },
        "warnings": {
            "missing_inline_bold": missing_inline_bold,
            "note_mode_skipped_catalog_entities": missing_catalog_entities if effective_mode == "note" else [],
        },
        "backlinks": backlinks_info,
        "edited_syntax_issues": edit_analysis["syntax_issues"],
        "backup": {
            "path": str(orig_path),
            "deleted": bak_deleted,
            "action": bak_action,
        },
    }


def render_progress(idx: int, total: int, label: str) -> None:
    width = 20
    filled = int((idx / total) * width) if total else width
    bar = "#" * filled + "-" * (width - filled)
    pct = int((idx / total) * 100) if total else 100
    short_label = label if len(label) <= 40 else "..." + label[-37:]
    sys.stderr.write(f"\r[{bar}] {idx}/{total} ({pct}%) | {short_label:<40}")
    sys.stderr.flush()


def cmd_vault_scan(vault_root: pathlib.Path, excludes: set[str], top_n: int, as_json: bool) -> int:
    if not vault_root.is_dir():
        print(f"Vault directory not found: {vault_root}", file=sys.stderr)
        return 2

    md_files: list[pathlib.Path] = []
    for root, dirs, files in os.walk(vault_root):
        dirs[:] = sorted(d for d in dirs if d not in excludes)
        for fname in sorted(files):
            if fname.endswith(".md"):
                md_files.append(pathlib.Path(root) / fname)

    total = len(md_files)
    results: list[dict[str, Any]] = []
    for idx, fpath in enumerate(md_files, 1):
        render_progress(idx, total, str(fpath.relative_to(vault_root)))
        try:
            text, has_bom = read_utf8_no_bom(fpath)
        except Exception as exc:
            results.append({"file": str(fpath.relative_to(vault_root)), "error": str(exc), "score": 999})
            continue
        stats = compute_stats(text, fpath.stat().st_size, has_bom)
        analysis = analyze_markdown(text)
        dups = analysis["duplicates"]
        dup_score = (
            len(dups["repeated_headings"]) * 3
            + len(dups["repeated_urls"]) * 2
            + len(dups["repeated_lines"]) * 2
            + len(dups["version_markers"]) * 5
            + len(dups["ai_filler_hits"]) * 2
        )
        syntax_score = len(analysis["syntax_issues"]) * 4
        bom_score = 2 if has_bom else 0
        total_score = dup_score + syntax_score + bom_score
        if total_score > 0 or stats["lines"] >= 300:
            results.append(
                {
                    "file": str(fpath.relative_to(vault_root)),
                    "score": total_score,
                    "lines": stats["lines"],
                    "tokens_bpe_est": stats["tokens_bpe_est"],
                    "syntax_issues": len(analysis["syntax_issues"]),
                    "dup_headings": len(dups["repeated_headings"]),
                    "dup_urls": len(dups["repeated_urls"]),
                    "dup_lines": len(dups["repeated_lines"]),
                    "version_markers": len(dups["version_markers"]),
                    "ai_filler": len(dups["ai_filler_hits"]),
                }
            )
    if total:
        sys.stderr.write("\n")

    results.sort(key=lambda r: (-r["score"], -r.get("lines", 0)))
    payload = {
        "vault_root": str(vault_root),
        "total_md_files": total,
        "flagged_count": len([r for r in results if r["score"] > 0]),
        "candidates": results[:top_n],
    }

    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"Vault: {vault_root} ({total} Markdown files, {payload['flagged_count']} flagged)")
        for item in payload["candidates"]:
            if "error" in item:
                print(f"  [ERR] {item['file']}: {item['error']}")
                continue
            print(
                f"  [score={item['score']:>2}] {item['file']} "
                f"({item['lines']}L, ~{item['tokens_bpe_est']} tok | "
                f"syntax={item['syntax_issues']}, dupH={item['dup_headings']}, "
                f"dupU={item['dup_urls']}, dupL={item['dup_lines']}, "
                f"ver={item['version_markers']}, filler={item['ai_filler']})"
            )
    return 0


