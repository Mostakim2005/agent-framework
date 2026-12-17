"""Modular Markdown and Obsidian audit package."""

from .analyzer import analyze_markdown, extract_preservation_sets, resolve_backup_path, scan_incoming_backlinks
from .cli import ensure_obsidian_running, main
from .parser import compute_stats, is_plugin_lang, normalize_heading, parse_frontmatter, read_utf8_no_bom, strip_url_trailing
from .verifier import cmd_vault_scan, render_progress, verify_lossless

__all__ = [
    "analyze_markdown",
    "cmd_vault_scan",
    "compute_stats",
    "ensure_obsidian_running",
    "extract_preservation_sets",
    "is_plugin_lang",
    "main",
    "normalize_heading",
    "parse_frontmatter",
    "read_utf8_no_bom",
    "render_progress",
    "resolve_backup_path",
    "scan_incoming_backlinks",
    "strip_url_trailing",
    "verify_lossless",
]
