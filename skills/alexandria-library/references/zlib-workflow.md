# Z-Library Acquisition, Metadata Normalization & Routing Reference

## 1. Before Downloading (Deduplication Gate)
1. Query the local library first:
   ```powershell
   uv run python E:\Books\catalogs\search_books.py "<title-or-author>" --json
   ```
2. If absent, search Z-Library via ISBN-13 (preferred for exact edition match) or title:
   ```powershell
   uv run python E:\Books\catalogs\zlib_fetch.py search "<isbn-or-query>" --count 10 --json
   ```

## 2. Staging, Metadata Cleaning & Filing
1. Stage new downloads in `E:\Books\_inbox\` (`zlib_fetch.py download <id:hash> --dest _inbox --json`).
   - `zlib_fetch.py` automatically switches `zacc` to the account with remaining daily quota (`daily_remaining > 0`).
   - If network requests time out, run `zlib doctor` to refresh working mirrors.
2. Normalize embedded metadata & filename (`Title - Author.ext`) using `zlib meta`:
   ```powershell
   zlib meta "E:\Books\_inbox\<file>" --fetch --rename --json
   ```
   - Verify no scrape tags (`z-lib`, `libgen`, `9wsodl`) or `(1)` counters remain.
3. Move the cleaned file from `E:\Books\_inbox\` to the matching domain/subfolder (`E:\Books\AGENTS.md` Section 3 router):
   - STEM textbooks -> specific subject subfolder (e.g., `Computer Science\Data Structure and Algorithm\`, `Electrical Engineering\Electronics\`, `Mathematics\Calculus\`)
   - Humanities / General / Thinking / Politics -> domain root or topic subfolder
4. Rebuild catalogs:
   ```powershell
   uv run python E:\Books\catalogs\ingest_sync.py --json
   ```
5. Index in `RAG Manager` (text-only first per `PC Manager/contracts/rag-and-decisions.md`):
   ```powershell
   Push-Location "C:\Users\kazir\Documents\Agentic Harness\RAG Manager"
   rag-manager ingest-book "<E:\Books\...\Book - Author.pdf>" --images none --json
   Pop-Location
   ```

## 3. Account & Security Rules
- **Never** print or commit `~/.config/zlib/session.json` cookies or `~/.config/zlib-accounts/profiles/*/session.json`.
- `zacc` and `zlib.exe` stay independent of `E:\Books`; never store credentials inside `E:\Books`.
