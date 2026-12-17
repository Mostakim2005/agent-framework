---
name: alexandria-library
description: >-
  Use when searching, auditing, cataloging, deduplicating, renaming, or acquiring books in
  E:\Books (Alexandria Library), or when using ZLib Manager (zacc) and heartleo.zlib (zlib) CLI/TUI
  across the 4 Z-Library accounts. Do NOT use for Obsidian Markdown note cleanup (use
  markdown-organizer) or general study tutoring loops (use pentagram-study-bridge).
---

# Alexandria Library & Z-Library Manager (`alexandria-library`)

Manages `E:\Books` (`catalogs/alexandria_dual_variants.db`, JSON mirrors, and 9 Markdown catalogs) together with `ZLib Manager` (`zacc.exe`, 4 Z-Library accounts = 40/day quota) and `heartleo.zlib` (`zlib.exe`).

## 1. Zero-Token Search & Library Hygiene (Never Bulk-Read Catalogs)

All helper scripts live in `E:\Books\catalogs\` (Python 3 stdlib only, `--json` supported):

```powershell
# Search books by title, author, domain, or format
uv run python E:\Books\catalogs\search_books.py "<query>" --json

# Dry-run or apply filesystem -> SQLite + JSON + 9 Markdown catalog sync
uv run python E:\Books\catalogs\ingest_sync.py --dry-run --json
uv run python E:\Books\catalogs\ingest_sync.py --json

# Audit untracked files, SHA-256 duplicates, (1)/(2) counters, and AGENTS.md links
uv run python E:\Books\catalogs\audit_library.py --json

# Switch all filenames between canonical and colloquial (also rebuilds JSON & MD)
uv run python E:\Books\catalogs\switch_naming_variant.py --to canonical --json
```

**Rules:**
1. **Never** read `catalog_index.json`, `alexandria_dual_variants.json`, or `catalogs/*.md` whole into LLM context — use `search_books.py`.
2. **Always** run `ingest_sync.py` after adding, moving, or renaming any book so SQLite, JSON, and all 9 `.md` catalogs remain in sync.
3. **Never** run destructive cleanups without checking SHA-256 equality (`audit_library.py` quarantines exact byte duplicates to `E:\Books\_inbox\_duplicates\`).

## 2. Z-Library Acquisition (`zacc` + `zlib` CLI vs. TUI)

`heartleo.zlib` (`zlib.exe`) provides **both** an interactive terminal UI (`zlib tui`) and scriptable CLI/MCP (`zlib search`, `zlib download`, `zlib meta`, `zlib profile`, `zlib mcp`). `ZLib Manager` (`zacc.exe`) rotates among your 4 saved accounts (`hasibul90000hhf`, `kazirafik1978`, `kazirafiq1971`, `mostakimgames01` — 10 downloads/day each).

- **For agents & scripts:** Always use `E:\Books\catalogs\zlib_fetch.py` (wraps `zacc` + `zlib` CLI; never spawn `zlib tui` from an agent).
- **For interactive human browsing:** Run `zacc tui [label]`.

```powershell
# 1. Check combined daily quota across all 4 accounts
uv run python E:\Books\catalogs\zlib_fetch.py status --json

# 2. Search Z-Library by ISBN-13 or title (check local library with search_books.py first!)
uv run python E:\Books\catalogs\zlib_fetch.py search "9781449373320" --ext pdf --ext epub --json

# 3. Download into E:\Books\_inbox\ with auto-quota rotation & zlib meta --rename
uv run python E:\Books\catalogs\zlib_fetch.py download <id:hash> --dest _inbox --json
```

See [references/zlib-workflow.md](references/zlib-workflow.md) for staging, `zlib meta --fetch --rename` normalization, domain routing, and `RAG Manager` ingestion (`rag-manager ingest-book --images none`).

## 3. Moving Books & `RAG Manager` Parity

Whenever a book already indexed in `RAG Manager` (`C:\Users\kazir\Documents\Agentic Harness\RAG Manager`) is moved or renamed, run from `RAG Manager`'s directory:

```powershell
rag-manager ingest-book "<new-absolute-path>" --images none --json
```

Then run `uv run python E:\Books\catalogs\ingest_sync.py --json` so `E:\Books` catalogs and `RAG Manager` stay aligned.
