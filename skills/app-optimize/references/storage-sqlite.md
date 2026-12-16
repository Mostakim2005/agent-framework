# Storage, RAM & Local SQLite Blueprint

Load when designing or optimizing local databases, note/finance/clipboard/music indexes, caches, deduplication, or large-file I/O.

## 1. Local SQLite Speed Baseline

Prefer a single tuned local SQLite database over scanning thousands of loose JSON/Markdown files at startup.

### Mandatory PRAGMAs (Apply Per Connection)
- `PRAGMA journal_mode = WAL;` — concurrent readers + writers without blocking UI reads.
- `PRAGMA synchronous = NORMAL;` — safe in WAL mode, 2–10x faster commits.
- `PRAGMA cache_size = -65536;` — 64 MB page cache on desktop (`-16384` [16 MB] on Android).
- `PRAGMA temp_store = MEMORY;` — keeps `ORDER BY` / `GROUP BY` scratch tables in RAM.
- `PRAGMA mmap_size = 268435456;` — 256 MB memory-mapped I/O on desktop (smaller on mobile).
  - **Windows & Removable-Drive Caveat:** Enable `mmap_size` **only** on local SSD/HDD paths (never network/SMB shares or unreliable removable drives). On Windows, ensure all connections close cleanly (or set `PRAGMA mmap_size = 0;` before rename/delete/backup) to avoid `EBUSY` file-lock errors.

### Query & Write Discipline
- **Sub-10 ms Search (`FTS5`):** Use external-content `FTS5` virtual tables with `trigram` or `prefix` tokenizers for instant search across 50k+ notes, tracks, or clips.
- **Keyset (Cursor) Pagination, Never `OFFSET`:** Replace `LIMIT 50 OFFSET 50000` with `WHERE id < ? ORDER BY id DESC LIMIT 50` so page 10,000 stays `O(log N)`.
- **Verify Plans:** Run `EXPLAIN QUERY PLAN` on hot queries to confirm index usage and zero unintended `SCAN` on large tables.
- **Batch Writes:** Wrap bulk inserts/updates in explicit `BEGIN TRANSACTION ... COMMIT` blocks (~5 ms for 1,000 rows vs. seconds of individual flushes).
- **Append-Only Ledgers + Materialized Rollups:** For finance/audit logs, store immutable transactions and maintain incrementally updated monthly/category rollup tables so dashboard charts render in `< 2 ms`.

## 2. RAM & Disk Hygiene

- **Bounded LRU Caches:** Never use unbounded maps/dicts as caches. Enforce explicit caps (e.g., max 128 MB RAM, max 1 GB disk) with LRU eviction.
- **Content-Addressable Deduplication:** Hash incoming blobs (clipboard images, attachments, clipped assets) with `BLAKE3` or `SHA-256`; if the digest exists on disk, store a 32-byte pointer instead of duplicating bytes.
- **Streaming & Ring Buffers:** Pipe large logs, archives, scrapes, or media through fixed-size ring buffers (`64 KB–4 MB`) instead of reading entire payloads into RAM.
- **Compression Tiers:**
  - Text / JSON / HTML archives -> **Zstd** (near raw-read speed, high compression ratio).
  - Cached thumbnails / manga pages / clipped images -> **WebP** or **AVIF** scaled to exact display dimensions.
