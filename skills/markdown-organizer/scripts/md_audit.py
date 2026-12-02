#!/usr/bin/env python3
"""Stdlib-only Markdown audit, duplicate scanner, token estimator, and lossless verifier."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import sys
from collections import Counter, defaultdict
from typing import Any

URL_RE = re.compile(r"https?://[^\s<>()\"']+")
BPE_PIECE_RE = re.compile(
    r"'s|'t|'re|'ve|'m|'ll|'d| ?[A-Za-z]+| ?[0-9]+| ?[^\sA-Za-z0-9]+|\s+"
)
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
PRICE_RE = re.compile(r"\$\d+(?:,\d{3})*(?:\.\d+)?")
WIKILINK_RE = re.compile(r"!?\[\[([^\[\]\n]+)\]\]")
CALLOUT_RE = re.compile(r"^\s*>\s*\[!([A-Za-z0-9_-]+)\]", re.MULTILINE)
INLINE_TAG_RE = re.compile(r"(?:^|\s)(#[A-Za-z][A-Za-z0-9_/-]*)")
BOLD_ENTITY_RE = re.compile(r"\*\*([^\*\n]{4,80}?)\*\*")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
TABLE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|(?:\s*:?-{2,}:?\s*\|)+\s*$")

STRAY_PASTE_LABELS = {
    "plaintext",
    "plain text",
    "bash",
    "sh",
    "shell",
    "powershell",
    "python",
    "json",
    "yaml",
    "markdown",
    "text",
    "code snippet",
    "copy",
    "copy code",
}

AI_FILLER_PATTERNS = [
    re.compile(r"^(?:want me to|would you like me to|let me know if you(?:'d| would)? like)\b", re.I),
    re.compile(r"^(?:straight answer first|here(?:'s| is) (?:the|a) (?:clean|full|updated|complete))\b", re.I),
    re.compile(r"^(?:if you want, i can|shall i)\b", re.I),
]

VERSION_MARKER_RE = re.compile(r"^#{1,3}\s*(?:version|v)\s*\d+\b", re.I)


def read_utf8_no_bom(path: pathlib.Path) -> tuple[str, bool]:
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig" if has_bom else "utf-8")
    return text, has_bom


def compute_stats(text: str, raw_bytes: int, has_bom: bool) -> dict[str, Any]:
    lines = text.splitlines()
    chars = len(text)
    words = len(text.split())
    pieces = BPE_PIECE_RE.findall(text)
    bpe_est = sum(1 if len(x.strip()) <= 10 else (len(x.strip()) + 4) // 5 for x in pieces)
    return {
        "lines": len(lines),
        "bytes": raw_bytes,
        "chars": chars,
        "words": words,
        "has_utf8_bom": has_bom,
        "tokens_chars_4": chars // 4,
        "tokens_dense_md": int(chars / 3.3) if chars else 0,
        "tokens_bpe_est": bpe_est,
    }


def strip_url_trailing(url: str) -> str:
    return url.rstrip(".,;:!?)]}>\"'")


def parse_frontmatter(lines: list[str]) -> tuple[int, list[str], bool]:
    """Return (end_line_idx_exclusive, key_names, unclosed_frontmatter)."""
    if not lines or lines[0].strip() != "---":
        return 0, [], False
    keys: list[str] = []
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return idx + 1, keys, False
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:", lines[idx])
        if m:
            keys.append(m.group(1))
    return 0, [], True


def analyze_markdown(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    fm_end, fm_keys, unclosed_fm = parse_frontmatter(lines)

    syntax_issues: list[dict[str, Any]] = []
    if unclosed_fm:
        syntax_issues.append({"type": "unclosed_frontmatter", "line": 1, "detail": "YAML frontmatter '---' is not closed"})

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_start_line = 0
    fence_lang = ""

    non_fence_lines: list[tuple[int, str]] = []
    heading_occurrences: dict[str, list[int]] = defaultdict(list)
    line_occurrences: dict[str, list[int]] = defaultdict(list)
    ai_filler_hits: list[dict[str, Any]] = []
    version_markers: list[dict[str, Any]] = []

    blank_run = 0
    table_expected_cols: int | None = None
    table_start_line = 0

    for idx, line in enumerate(lines):
        lineno = idx + 1
        if idx < fm_end:
            continue

        fm_match = FENCE_RE.match(line)
        if fm_match:
            marker = fm_match.group(2)
            rest = fm_match.group(3).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                fence_start_line = lineno
                fence_lang = rest.split()[0] if rest else ""
                # Check previous non-blank line for stray paste label
                prev_idx = idx - 1
                while prev_idx >= fm_end and not lines[prev_idx].strip():
                    prev_idx -= 1
                if prev_idx >= fm_end:
                    prev_clean = lines[prev_idx].strip().lower().rstrip(":")
                    if prev_clean in STRAY_PASTE_LABELS and not fence_lang:
                        syntax_issues.append(
                            {
                                "type": "stray_paste_label",
                                "line": prev_idx + 1,
                                "detail": f"Stray label '{lines[prev_idx].strip()}' before unlabeled code fence at line {lineno}",
                            }
                        )
                table_expected_cols = None
                blank_run = 0
                continue
            elif marker[0] == fence_char and len(marker) >= fence_len and not rest:
                in_fence = False
                fence_char = ""
                fence_len = 0
                blank_run = 0
                continue

        if in_fence:
            continue

        non_fence_lines.append((lineno, line))
        stripped = line.strip()

        if not stripped:
            blank_run += 1
            if blank_run == 4:
                syntax_issues.append(
                    {"type": "excessive_blank_lines", "line": lineno, "detail": "4+ consecutive blank lines"}
                )
            table_expected_cols = None
            continue
        blank_run = 0

        # Table consistency check
        if TABLE_ROW_RE.match(line):
            # Split unescaped pipes
            cells = re.split(r"(?<!\\)\|", stripped)[1:-1]
            col_count = len(cells)
            if table_expected_cols is None:
                table_expected_cols = col_count
                table_start_line = lineno
            elif col_count != table_expected_cols:
                syntax_issues.append(
                    {
                        "type": "ragged_table_row",
                        "line": lineno,
                        "detail": f"Table started at line {table_start_line} with {table_expected_cols} cols, row has {col_count}",
                    }
                )
            continue
        else:
            table_expected_cols = None

        # Headings
        hm = HEADING_RE.match(stripped)
        if hm:
            norm_h = re.sub(r"[*_`]+", "", hm.group(2)).strip().lower()
            norm_h = re.sub(r"\s+", " ", norm_h)
            heading_occurrences[norm_h].append(lineno)
            if VERSION_MARKER_RE.match(stripped):
                version_markers.append({"line": lineno, "text": stripped})
            continue

        # AI conversational filler check
        for pat in AI_FILLER_PATTERNS:
            if pat.search(stripped):
                ai_filler_hits.append({"line": lineno, "preview": stripped[:90]})
                break

        # Exact duplicate long prose/list lines
        if len(stripped) >= 45 and not TABLE_SEP_RE.match(stripped):
            line_occurrences[stripped].append(lineno)

    if in_fence:
        syntax_issues.append(
            {
                "type": "unclosed_code_fence",
                "line": fence_start_line,
                "detail": f"Code fence '{fence_char * fence_len}' opened at line {fence_start_line} ({fence_lang or 'no lang'}) is never closed",
            }
        )

    # URL duplicates across non-fence text (plus entire text for extraction)
    url_occurrences: dict[str, list[int]] = defaultdict(list)
    for lineno, line in non_fence_lines:
        for raw_u in URL_RE.findall(line):
            url_occurrences[strip_url_trailing(raw_u)].append(lineno)

    duplicate_urls = {u: lns for u, lns in url_occurrences.items() if len(lns) > 1}
    duplicate_headings = {h: lns for h, lns in heading_occurrences.items() if len(lns) > 1}
    duplicate_lines = {
        (ln[:80] + ("..." if len(ln) > 80 else "")): lns
        for ln, lns in line_occurrences.items()
        if len(lns) > 1
    }

    non_fence_text = "\n".join(l for _, l in non_fence_lines)
    wikilinks = sorted(set(WIKILINK_RE.findall(non_fence_text)))
    callouts = sorted(set(CALLOUT_RE.findall(non_fence_text)))
    tags = sorted(set(INLINE_TAG_RE.findall(non_fence_text)))

    return {
        "syntax_issues": syntax_issues,
        "duplicates": {
            "repeated_headings": duplicate_headings,
            "repeated_urls": duplicate_urls,
            "repeated_lines": duplicate_lines,
            "version_markers": version_markers,
            "ai_filler_hits": ai_filler_hits,
        },
        "obsidian": {
            "frontmatter_keys": fm_keys,
            "wikilinks_and_embeds_count": len(wikilinks),
            "callouts": callouts,
            "inline_tags_count": len(tags),
        },
    }


def extract_preservation_sets(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    fm_end, fm_keys, _ = parse_frontmatter(lines)

    in_fence = False
    fence_char = ""
    fence_len = 0
    non_fence_lines: list[str] = []

    for idx, line in enumerate(lines):
        if idx < fm_end:
            continue
        fm_match = FENCE_RE.match(line)
        if fm_match:
            marker = fm_match.group(2)
            rest = fm_match.group(3).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            elif marker[0] == fence_char and len(marker) >= fence_len and not rest:
                in_fence = False
                fence_char = ""
                fence_len = 0
                continue
        if not in_fence:
            non_fence_lines.append(line)

    body = "\n".join(non_fence_lines)
    urls = sorted({strip_url_trailing(u) for u in URL_RE.findall(text)})
    prices = sorted(set(PRICE_RE.findall(body)))
    wikilinks = sorted(set(WIKILINK_RE.findall(body)))

    code_ids: set[str] = set()
    for span in INLINE_CODE_RE.findall(body):
        cleaned = span.strip()
        # Keep meaningful identifiers/commands/model IDs (>= 3 chars, not just punctuation)
        if len(cleaned) >= 3 and any(c.isalnum() for c in cleaned) and not cleaned.startswith("http"):
            code_ids.add(cleaned)

    bold_entities: set[str] = set()
    for ent in BOLD_ENTITY_RE.findall(body):
        cleaned = re.sub(r"\s+", " ", ent.strip(" :—–-.,"))
        if len(cleaned) >= 4 and any(c.isalpha() for c in cleaned):
            # Skip generic table header labels like "Best For" or "Option"
            if cleaned.lower() not in {"best for", "option", "pros", "cons", "title", "platform", "notes"}:
                bold_entities.add(cleaned)

    return {
        "frontmatter_keys": fm_keys,
        "urls": urls,
        "prices": prices,
        "wikilinks": wikilinks,
        "code_ids": sorted(code_ids),
        "bold_entities": sorted(bold_entities),
    }


def verify_lossless(
    orig_path: pathlib.Path,
    edited_path: pathlib.Path,
    cleanup_bak: bool,
    allow_drop: bool,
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
    edit_fm_set = set(orig_sets["frontmatter_keys"]) & set(edit_sets["frontmatter_keys"])

    missing_urls = [u for u in orig_sets["urls"] if u not in edit_url_set]
    missing_wikilinks = [w for w in orig_sets["wikilinks"] if w not in edit_wikilink_set]
    missing_fm_keys = [k for k in orig_sets["frontmatter_keys"] if k not in edit_fm_set]

    # Check inline code IDs (allow formatted/unwrapped presence in edited text)
    missing_code_ids = [
        cid for cid in orig_sets["code_ids"] if cid.lower() not in edit_text_lower
    ]

    # Check exact prices (allow consolidated range like $0.173-$0.198 where each endpoint appears)
    missing_prices = [p for p in orig_sets["prices"] if p not in edit_text]

    # Check bold entities still exist somewhere in edited text (case-insensitive)
    missing_entities = [
        ent for ent in orig_sets["bold_entities"] if ent.lower() not in edit_text_lower
    ]

    critical_syntax = [
        issue
        for issue in edit_analysis["syntax_issues"]
        if issue["type"] in {"unclosed_code_fence", "unclosed_frontmatter", "ragged_table_row"}
    ]

    failures = []
    if missing_urls:
        failures.append("missing_urls")
    if missing_wikilinks:
        failures.append("missing_wikilinks")
    if missing_fm_keys:
        failures.append("missing_frontmatter_keys")
    if missing_code_ids:
        failures.append("missing_code_ids")
    if missing_prices:
        failures.append("missing_prices")
    if missing_entities:
        failures.append("missing_entities")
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
            "code_ids": missing_code_ids,
            "prices": missing_prices,
            "entities": missing_entities,
        },
        "edited_syntax_issues": edit_analysis["syntax_issues"],
        "backup": {
            "path": str(orig_path),
            "deleted": bak_deleted,
            "action": bak_action,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit, scan duplicates/syntax, estimate tokens, and verify lossless Markdown edits."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="Scan a Markdown file for stats, syntax issues, and duplicates.")
    p_scan.add_argument("file", help="Path to Markdown file")
    p_scan.add_argument("--backup", action="store_true", help="Always create <file>.bak before editing")
    p_scan.add_argument(
        "--auto-backup",
        action="store_true",
        help="Create <file>.bak automatically if file exceeds threshold",
    )
    p_scan.add_argument("--threshold-lines", type=int, default=300)
    p_scan.add_argument("--threshold-bytes", type=int, default=15360)
    p_scan.add_argument("--json", action="store_true", help="Emit JSON output")

    p_ver = sub.add_parser("verify", help="Verify edited file preserved all data from original/.bak.")
    p_ver.add_argument("original", help="Original or .bak Markdown file path")
    p_ver.add_argument("edited", help="Edited Markdown file path")
    p_ver.add_argument(
        "--cleanup-bak",
        action="store_true",
        help="Delete original .bak file ONLY if lossless verification passes",
    )
    p_ver.add_argument(
        "--allow-drop",
        action="store_true",
        help="Allow missing items (use only when user explicitly requested trimming)",
    )
    p_ver.add_argument("--json", action="store_true", help="Emit JSON output")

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
        bak_path = pathlib.Path(str(target) + ".bak")
        should_bak = args.backup or (
            args.auto_backup
            and (stats["lines"] > args.threshold_lines or raw_bytes > args.threshold_bytes)
        )
        if should_bak:
            shutil.copy2(target, bak_path)
            bak_created = True

        result = {
            "file": str(target),
            "stats": stats,
            "backup": {"created": bak_created, "path": str(bak_path) if bak_created else None},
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
            if bak_created:
                print(f"Backup created: {bak_path}")
        return 0

    if args.cmd == "verify":
        orig = pathlib.Path(args.original)
        edited = pathlib.Path(args.edited)
        if not orig.is_file() or not edited.is_file():
            print("Original or edited file not found.", file=sys.stderr)
            return 2
        result = verify_lossless(orig, edited, args.cleanup_bak, args.allow_drop)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            status = "PASSED" if result["passed"] else "FAILED"
            print(f"Lossless Audit: {status}")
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

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
