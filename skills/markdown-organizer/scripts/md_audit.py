#!/usr/bin/env python3
"""Stdlib-only Markdown & Obsidian vault audit, duplicate scanner, token estimator, and lossless verifier."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from typing import Any

URL_RE = re.compile(r"https?://[^\s<>()\"']+")
BPE_PIECE_RE = re.compile(
    r"'s|'t|'re|'ve|'m|'ll|'d| ?[A-Za-z]+| ?[0-9]+| ?[^\sA-Za-z0-9]+|\s+"
)
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
PRICE_RE = re.compile(r"\$\d+(?:,\d{3})*(?:\.\d+)?")
WIKILINK_RE = re.compile(r"!?\[\[([^\[\]\n]+)\]\]")
CALLOUT_RE = re.compile(r"^\s*>\s*\[!([A-Za-z0-9_-]+)\]")
INLINE_TAG_RE = re.compile(r"(?:^|\s)(#[A-Za-z][A-Za-z0-9_/-]*)")
BOLD_ENTITY_RE = re.compile(r"\*\*([^\*\n]{4,80}?)\*\*")
BOLD_ENTRY_LINE_RE = re.compile(r"^\s*(?:[-*+]\s+|\d+\.\s+)?\*\*([^\*\n]{4,80}?)\*\*")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
TABLE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|(?:\s*:?-{2,}:?\s*\|)+\s*$")
BLOCK_ID_RE = re.compile(r"(?:^|\s)(\^[A-Za-z0-9-]+)\s*$")
DATAVIEW_LINE_RE = re.compile(r"^\s*(?:[-*+]\s+)?([A-Za-z][A-Za-z0-9 _-]{0,40})::\s*(.*)$")
DATAVIEW_INLINE_RE = re.compile(r"[\[\(]([A-Za-z][A-Za-z0-9 _-]{0,40})::\s*([^\]\)\n]+)[\]\)]")
TASK_RE = re.compile(r"^\s*[-*+]\s+\[([^\[\]\n])\]\s+")
OBS_COMMENT_INLINE_RE = re.compile(r"%%.*?%%")

PROTECTED_PLUGIN_LANGS = {
    "dataview",
    "dataviewjs",
    "tasks",
    "tracker",
    "templater",
    "meta-bind",
    "meta-bind-embed",
    "button",
    "kanban",
}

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

DEFAULT_VAULT_EXCLUDES = {".obsidian", ".trash", ".git", "node_modules", ".ci-logs"}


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


def normalize_heading(text: str) -> str:
    cleaned = re.sub(r"[*_`]+", "", text).strip().lower()
    return re.sub(r"\s+", " ", cleaned)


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


def is_plugin_lang(lang: str) -> bool:
    low = lang.lower()
    return low in PROTECTED_PLUGIN_LANGS or low.startswith("ad-")


def analyze_markdown(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    fm_end, fm_keys, unclosed_fm = parse_frontmatter(lines)

    syntax_issues: list[dict[str, Any]] = []
    if unclosed_fm:
        syntax_issues.append(
            {"type": "unclosed_frontmatter", "line": 1, "detail": "YAML frontmatter '---' is not closed"}
        )

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_start_line = 0
    fence_lang = ""
    fence_lines: list[str] = []
    in_obs_comment = False
    obs_comment_start = 0

    non_fence_lines: list[tuple[int, str]] = []
    heading_occurrences: dict[str, list[int]] = defaultdict(list)
    line_occurrences: dict[str, list[int]] = defaultdict(list)
    ai_filler_hits: list[dict[str, Any]] = []
    version_markers: list[dict[str, Any]] = []
    plugin_blocks: list[dict[str, Any]] = []
    dataview_fields: set[str] = set()
    block_ids: list[str] = []
    callout_types: list[str] = []
    task_counts: Counter[str] = Counter()
    obs_comment_count = 0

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
                fence_lines = []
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
                if is_plugin_lang(fence_lang):
                    digest = hashlib.sha256("\n".join(fence_lines).encode("utf-8")).hexdigest()[:12]
                    plugin_blocks.append(
                        {"lang": fence_lang.lower(), "line": fence_start_line, "sha256_12": digest}
                    )
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_lang = ""
                fence_lines = []
                blank_run = 0
                continue

        if in_fence:
            fence_lines.append(line)
            continue

        # Handle multi-line Obsidian comments %% ... %%
        stripped = line.strip()
        if not in_obs_comment and stripped.startswith("%%") and stripped.count("%%") == 1:
            in_obs_comment = True
            obs_comment_start = lineno
            obs_comment_count += 1
            table_expected_cols = None
            continue
        if in_obs_comment:
            if "%%" in stripped:
                in_obs_comment = False
            continue

        # Inline %%...%% comments
        inline_comments = OBS_COMMENT_INLINE_RE.findall(line)
        if inline_comments:
            obs_comment_count += len(inline_comments)

        non_fence_lines.append((lineno, line))

        if not stripped:
            blank_run += 1
            if blank_run == 4:
                syntax_issues.append(
                    {"type": "excessive_blank_lines", "line": lineno, "detail": "4+ consecutive blank lines"}
                )
            table_expected_cols = None
            continue
        blank_run = 0

        # Track block IDs (^abc123)
        bm = BLOCK_ID_RE.search(line)
        if bm:
            block_ids.append(bm.group(1))

        # Track Callouts (> [!type])
        cm = CALLOUT_RE.match(line)
        if cm:
            callout_types.append(cm.group(1).lower())

        # Track Tasks (- [ ], - [x], etc.)
        tm = TASK_RE.match(line)
        if tm:
            task_counts[tm.group(1)] += 1

        # Track Dataview fields
        dvm = DATAVIEW_LINE_RE.match(line)
        if dvm and not TABLE_ROW_RE.match(line):
            dataview_fields.add(dvm.group(1).strip().lower())
        for dvi_k, _ in DATAVIEW_INLINE_RE.findall(line):
            dataview_fields.add(dvi_k.strip().lower())

        # Table consistency check
        if TABLE_ROW_RE.match(line):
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
            norm_h = normalize_heading(hm.group(2))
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
    if in_obs_comment:
        syntax_issues.append(
            {
                "type": "unclosed_obsidian_comment",
                "line": obs_comment_start,
                "detail": f"Obsidian comment '%%' opened at line {obs_comment_start} is never closed",
            }
        )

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
            "headings": sorted(heading_occurrences.keys()),
            "block_ids": sorted(set(block_ids)),
            "callouts": sorted(set(callout_types)),
            "callout_count": len(callout_types),
            "dataview_fields": sorted(dataview_fields),
            "plugin_blocks": plugin_blocks,
            "task_counts": dict(task_counts),
            "comment_blocks_count": obs_comment_count,
            "inline_tags_count": len(tags),
        },
    }


def extract_preservation_sets(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    fm_end, fm_keys, _ = parse_frontmatter(lines)

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_lang = ""
    fence_lines: list[str] = []
    non_fence_lines: list[str] = []

    plugin_blocks: list[tuple[str, str]] = []
    callout_headers: Counter[str] = Counter()
    task_counts: Counter[str] = Counter()
    dataview_fields: set[str] = set()
    block_ids: set[str] = set()
    headings_norm: set[str] = set()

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
                fence_lang = rest.split()[0].lower() if rest else ""
                fence_lines = []
                continue
            elif marker[0] == fence_char and len(marker) >= fence_len and not rest:
                if is_plugin_lang(fence_lang):
                    digest = hashlib.sha256("\n".join(fence_lines).encode("utf-8")).hexdigest()[:12]
                    plugin_blocks.append((fence_lang, digest))
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_lang = ""
                fence_lines = []
                continue
        if in_fence:
            fence_lines.append(line)
            continue

        non_fence_lines.append(line)
        hm = HEADING_RE.match(line.strip())
        if hm:
            headings_norm.add(normalize_heading(hm.group(2)))
        bm = BLOCK_ID_RE.search(line)
        if bm:
            block_ids.add(bm.group(1))
        cm = CALLOUT_RE.match(line)
        if cm:
            callout_headers[cm.group(1).lower()] += 1
        tm = TASK_RE.match(line)
        if tm:
            task_counts[tm.group(1)] += 1
        dvm = DATAVIEW_LINE_RE.match(line)
        if dvm and not TABLE_ROW_RE.match(line):
            dataview_fields.add(dvm.group(1).strip().lower())
        for dvi_k, _ in DATAVIEW_INLINE_RE.findall(line):
            dataview_fields.add(dvi_k.strip().lower())

    body = "\n".join(non_fence_lines)
    urls = sorted({strip_url_trailing(u) for u in URL_RE.findall(text)})
    prices = sorted(set(PRICE_RE.findall(body)))
    wikilinks = sorted(set(WIKILINK_RE.findall(body)))

    code_ids: set[str] = set()
    for span in INLINE_CODE_RE.findall(body):
        cleaned = span.strip()
        if len(cleaned) >= 3 and any(c.isalnum() for c in cleaned) and not cleaned.startswith("http"):
            code_ids.add(cleaned)

    catalog_entities: set[str] = set()
    inline_bold: set[str] = set()
    for line in non_fence_lines:
        is_entry = bool(BOLD_ENTRY_LINE_RE.match(line) or TABLE_ROW_RE.match(line))
        for ent in BOLD_ENTITY_RE.findall(line):
            cleaned = re.sub(r"\s+", " ", ent.strip(" :—–-.,"))
            if len(cleaned) >= 4 and any(c.isalpha() for c in cleaned):
                if cleaned.lower() in {"best for", "option", "pros", "cons", "title", "platform", "notes"}:
                    continue
                if is_entry:
                    catalog_entities.add(cleaned)
                else:
                    inline_bold.add(cleaned)

    comments = sorted(
        {
            c.strip()
            for c in re.findall(r"%%([\s\S]*?)%%", body)
            if len(c.strip()) >= 4
        }
    )

    return {
        "frontmatter_keys": fm_keys,
        "urls": urls,
        "prices": prices,
        "wikilinks": wikilinks,
        "code_ids": sorted(code_ids),
        "catalog_entities": sorted(catalog_entities),
        "inline_bold": sorted(inline_bold),
        "block_ids": sorted(block_ids),
        "headings_norm": sorted(headings_norm),
        "callout_headers": dict(callout_headers),
        "task_counts": dict(task_counts),
        "dataview_fields": sorted(dataview_fields),
        "plugin_blocks": sorted(plugin_blocks),
        "comments": comments,
    }


def scan_incoming_backlinks(vault_root: pathlib.Path, target_note: pathlib.Path) -> dict[str, Any]:
    """Scan vault .md files for links targeting target_note, including #Heading and ^block-id anchors."""
    stem_lower = target_note.stem.lower()
    try:
        rel_no_ext = target_note.resolve().relative_to(vault_root.resolve()).with_suffix("").as_posix().lower()
    except ValueError:
        rel_no_ext = stem_lower

    referencing_files: set[str] = set()
    referenced_headings: set[str] = set()
    referenced_block_ids: set[str] = set()
    total_links = 0

    for root, dirs, files in os.walk(vault_root):
        dirs[:] = [d for d in dirs if d not in DEFAULT_VAULT_EXCLUDES]
        for fname in files:
            if not fname.endswith(".md"):
                continue
            fpath = pathlib.Path(root) / fname
            if fpath.resolve() == target_note.resolve():
                continue
            try:
                content, _ = read_utf8_no_bom(fpath)
            except Exception:
                continue
            for raw_link in WIKILINK_RE.findall(content):
                target_part = raw_link.split("|", 1)[0].strip()
                if not target_part:
                    continue
                if "#" in target_part:
                    note_part, anchor = target_part.split("#", 1)
                else:
                    note_part, anchor = target_part, ""
                note_norm = note_part.strip().replace("\\", "/").lower()
                if note_norm.endswith(".md"):
                    note_norm = note_norm[:-3]
                if note_norm in {stem_lower, rel_no_ext}:
                    total_links += 1
                    referencing_files.add(str(fpath.relative_to(vault_root)))
                    anchor = anchor.strip()
                    if anchor.startswith("^"):
                        referenced_block_ids.add(anchor)
                    elif anchor:
                        referenced_headings.add(normalize_heading(anchor))

    return {
        "vault_root": str(vault_root),
        "total_incoming_links": total_links,
        "referencing_files": sorted(referencing_files),
        "referenced_headings": sorted(referenced_headings),
        "referenced_block_ids": sorted(referenced_block_ids),
    }


def resolve_backup_path(target: pathlib.Path, backup_dir: pathlib.Path | None) -> pathlib.Path:
    if backup_dir is None:
        return pathlib.Path(str(target) + ".bak")
    backup_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(str(target.resolve()).encode("utf-8")).hexdigest()[:8]
    return backup_dir / f"{target.name}.{digest}.bak"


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


def find_obsidian_executable(explicit_exe: str | None = None) -> pathlib.Path | None:
    if explicit_exe:
        p = pathlib.Path(explicit_exe)
        if p.is_file():
            return p
    reg_path = pathlib.Path.home() / ".local" / "share" / "ecosystem-registry.json"
    if reg_path.is_file():
        try:
            reg = json.loads(reg_path.read_text(encoding="utf-8"))
            exe = reg.get("apps", {}).get("obsidian", {}).get("executable")
            if exe and pathlib.Path(exe).is_file():
                return pathlib.Path(exe)
        except Exception:
            pass
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            cand = pathlib.Path(local_app) / "Programs" / "Obsidian" / "Obsidian.exe"
            if cand.is_file():
                return cand
    found = shutil.which("obsidian") or shutil.which("Obsidian")
    return pathlib.Path(found) if found else None


def probe_agent_manager_health(port: int = 27125, timeout: float = 1.5) -> dict[str, Any] | None:
    url = f"http://127.0.0.1:{port}/health"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None
    return None


def is_obsidian_process_running() -> bool:
    if os.name == "nt":
        try:
            out = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq Obsidian.exe", "/NH"],
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout
            return "Obsidian.exe" in out
        except Exception:
            return False
    try:
        res = subprocess.run(["pgrep", "-xi", "obsidian"], capture_output=True, timeout=5)
        return res.returncode == 0
    except Exception:
        return False


def ensure_obsidian_running(
    vault_name: str | None = None,
    port: int = 27125,
    wait_seconds: int = 15,
    no_launch: bool = False,
    explicit_exe: str | None = None,
) -> dict[str, Any]:
    health = probe_agent_manager_health(port=port)
    proc_running = is_obsidian_process_running()
    if health and health.get("ok"):
        active_vault = health.get("vaultName")
        return {
            "ok": True,
            "status": "already_running",
            "launched": False,
            "process_running": True,
            "bridge_ready": True,
            "bridge_url": f"http://127.0.0.1:{port}",
            "active_vault": active_vault,
            "vault_matches": (vault_name is None or active_vault == vault_name),
        }

    if proc_running and not health:
        launched = False
        if vault_name and not no_launch and os.name == "nt":
            os.startfile(f"obsidian://open?vault={urllib.parse.quote(vault_name)}")  # type: ignore[attr-defined]
            launched = True
            deadline = time.monotonic() + min(wait_seconds, 10)
            while time.monotonic() < deadline:
                health = probe_agent_manager_health(port=port)
                if health and health.get("ok"):
                    return {
                        "ok": True,
                        "status": "already_running_uri_opened",
                        "launched": launched,
                        "process_running": True,
                        "bridge_ready": True,
                        "bridge_url": f"http://127.0.0.1:{port}",
                        "active_vault": health.get("vaultName"),
                        "vault_matches": (vault_name is None or health.get("vaultName") == vault_name),
                    }
                time.sleep(0.5)
        return {
            "ok": True,
            "status": "process_running_no_bridge",
            "launched": launched,
            "process_running": True,
            "bridge_ready": False,
            "bridge_url": None,
            "active_vault": None,
            "vault_matches": None,
        }

    if no_launch:
        return {
            "ok": False,
            "status": "not_running",
            "launched": False,
            "process_running": False,
            "bridge_ready": False,
            "bridge_url": None,
            "active_vault": None,
            "vault_matches": None,
        }

    exe = find_obsidian_executable(explicit_exe)
    if exe is None and not (vault_name and os.name == "nt"):
        return {
            "ok": False,
            "status": "executable_not_found",
            "launched": False,
            "process_running": False,
            "bridge_ready": False,
            "bridge_url": None,
            "active_vault": None,
            "vault_matches": None,
        }

    if vault_name and os.name == "nt":
        os.startfile(f"obsidian://open?vault={urllib.parse.quote(vault_name)}")  # type: ignore[attr-defined]
    elif os.name == "nt":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen([str(exe)], creationflags=flags, close_fds=True)
    else:
        subprocess.Popen([str(exe)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    deadline = time.monotonic() + max(1, wait_seconds)
    while time.monotonic() < deadline:
        health = probe_agent_manager_health(port=port)
        if health and health.get("ok"):
            active_vault = health.get("vaultName")
            return {
                "ok": True,
                "status": "launched",
                "launched": True,
                "process_running": True,
                "bridge_ready": True,
                "bridge_url": f"http://127.0.0.1:{port}",
                "active_vault": active_vault,
                "vault_matches": (vault_name is None or active_vault == vault_name),
            }
        if is_obsidian_process_running() and time.monotonic() + 1 >= deadline:
            break
        time.sleep(0.5)

    proc_now = is_obsidian_process_running()
    return {
        "ok": proc_now,
        "status": "launched_no_bridge" if proc_now else "launch_timeout",
        "launched": True,
        "process_running": proc_now,
        "bridge_ready": False,
        "bridge_url": None,
        "active_vault": None,
        "vault_matches": None,
    }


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
