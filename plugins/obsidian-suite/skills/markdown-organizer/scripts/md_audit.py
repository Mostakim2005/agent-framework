#!/usr/bin/env python3
"""Backward-compatible CLI and module entry point for md_audit package."""

from __future__ import annotations

import pathlib
import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from md_audit import (  # noqa: E402, F401
    analyze_markdown,
    cmd_vault_scan,
    compute_stats,
    ensure_obsidian_running,
    extract_preservation_sets,
    is_plugin_lang,
    main,
    normalize_heading,
    parse_frontmatter,
    read_utf8_no_bom,
    render_progress,
    resolve_backup_path,
    scan_incoming_backlinks,
    strip_url_trailing,
    verify_lossless,
)

if __name__ == "__main__":
    raise SystemExit(main())
