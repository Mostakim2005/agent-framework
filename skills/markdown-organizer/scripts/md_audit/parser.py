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


