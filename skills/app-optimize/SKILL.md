---
name: app-optimize
description: >-
  Use proactively before/during building performance-sensitive non-game software (desktop .exe,
  decoupled local Web GUIs, backend daemons, Android apps) or when profiling, benchmarking, and
  fixing latency, RAM/storage bloat, UI jank, SQLite slowness, multi-cloud sync, media/scraper
  overhead, or hot-path bottlenecks in TypeScript, Go, Python, Kotlin/Android, or C#/.NET. Do NOT
  use for game FPS/VRAM/draw calls (use game-optimize), full 14-module read-only code/security/ROI
  audits (use code-audit), CSS/visual polish or accessibility (use uiux-audit), or Windows OS-level
  throttling/port exhaustion (use windows-perf-net-triage).
---

# Universal App Optimization Framework (`app-optimize`)

Proactive **before/during building** performance architecture and active **measure -> optimize -> verify** loop for non-game software. Pairs with `code-audit` Module 3 for post-build read-only checks.

## 1. Three Universal Mental Models & Hard Budgets

1. **USE Method (Diagnose Before Editing):** For **CPU**, **RAM**, **Disk I/O**, and **Network**, inspect in order: **Errors** (timeouts, retries, failures) -> **Saturation** (queues, swapping, stalled threads) -> **Utilization**. High utilization with zero queue is healthy; moderate utilization with a growing queue is the real bottleneck.
2. **RAIL Human-Speed Budgets:**
   - **Response:** `< 50 ms` for clicks/taps/keys (`< 16 ms` for typing/WPM/editor hot paths).
   - **Animation / Scroll:** `< 16 ms` per frame (locked 60 FPS, zero layout thrash).
   - **Idle / Background:** Break heavy background work into `< 50 ms` chunks off the UI thread; keep **idle CPU `~0%`** via OS event hooks (zero polling loops).
   - **Cold Load:** Interactive shell in `< 1,000 ms` on desktop/local apps; lazy-load data and heavy views after window paint.
3. **Zero-Work Hierarchy (Optimize in Exact Order of Impact):**
   1. **Skip work** (ignore unchanged files, cull off-screen rows, coalesce duplicate fetches).
   2. **Defer work** (lazy-loading, dynamic `import()`, progressive hydration).
   3. **Do once & remember** (SQLite indexes/FTS5, memoization, content-addressed dedup).
   4. **Stream in bounded chunks** (ring buffers, HTTP Range, generators—never buffer huge payloads).
   5. **Offload off UI thread** (worker pools, goroutines, Web Workers/WASM, `Dispatchers.IO`/`Default`).

## 2. Five-Step Measure-First Optimization Loop

Never optimize blindly. Every performance refactor MUST follow this closed loop:

1. **Detect & Pin Repo Runtime:** Inspect `go.mod`, `pyproject.toml`, `package.json`, `build.gradle.kts`, `*.csproj`, or `.github/workflows/ci.yml` to pin the project's actual runtime/toolchain. Never emit unsupported future-version APIs.
2. **Baseline Measurement First:** Run a reproducible benchmark or profiler BEFORE editing logic (see `references/runtimes-profiling.md`). Record median & p99 latency (or frame drops), `allocs/op`, peak RAM (MB), and idle CPU (%).
3. **Apply Hot-Path Rules (Not Blind Blanket Bans):** Apply language hot-path rules only on **measured bottlenecks or large datasets (`>10k` items / hot loops)**—preserve clean readable code on cold paths (`AUDITS.md` Module 8). Do not add heavy dependencies (`Polars`/`DuckDB`/`NumPy`) unless data scale justifies them over stdlib or SQLite.
4. **Offload to Companion Engines:** Before hand-optimizing sorting, full-text search, analytics, or media processing in app code, offload to **SQLite (`WAL` + `FTS5`)**, **FFmpeg/mpv**, **GPU-composited transforms**, or **DuckDB/Polars** (when scale warrants).
5. **Re-Measure & Keep or Revert:** Re-run the exact Step 2 measurement and full unit test suite. Keep ONLY if tests pass AND the change delivers either `>= 15%` throughput/latency gain, `>= 30%` allocation/RAM drop, OR verified elimination of UI jank / p99 tail-latency stalls / unbounded memory leaks / idle-CPU polling. Otherwise revert.

## 3. On-Demand Submodule Router (Load Only 1–2 Matching Sheets)

| Domain / Task | Reference File | Load When |
| :--- | :--- | :--- |
| **Storage, RAM & SQLite** | `references/storage-sqlite.md` | SQLite WAL/FTS5/keyset/batching, Windows `mmap_size` caveat, bounded LRU, BLAKE3/SHA-256 dedup, ring buffers, Zstd/WebP/AVIF, ledgers. |
| **UI, Canvas & Rendering** | `references/ui-rendering.md` | Lists `>100` items, OS event hooks, debounce/`AbortController`, Web Workers/WASM, Canvas/WebGPU `>500` elements, zero-alloc typing, WS/SSE deltas. |
| **Network & Multi-Cloud** | `references/network-sync.md` | Multi-cloud VFS dir cache, adaptive HTTP Range, Singleflight dedup, SWR + ETag `304`, token-bucket rate limiters, circuit breakers, pooling. |
| **Media & Scrapers** | `references/media-scrapers.md` | GPU video decode + zero-copy surface, SQLite tag index + lazy thumbnails, `+2/-2` sliding-window preloader, downsampling, streaming scrapers. |
| **Runtimes & Profiling** | `references/runtimes-profiling.md` | Exact profiler commands & hot-path idioms for **Go**, **Python**, **TypeScript/Web GUI**, **Kotlin/Android**, and **C#/.NET**. |
| **Web Vitals & SEO** | `references/web-vitals-seo.md` | Core Web Vitals (LCP/INP/CLS), critical rendering path budgets, technical SEO crawlability, and web baseline hygiene. |

## 4. Mandatory 7-Item Pre-Commit Performance Gate

1. [ ] **Zero Unbounded Growth:** Every in-memory cache, disk cache, queue, and log has an explicit size/LRU cap.
2. [ ] **Zero UI-Thread Blocking:** No disk I/O, DB queries, network calls, regex backtracking, or heavy parsing on the UI thread.
3. [ ] **Zero Naive Polling:** Uses OS file/clipboard hooks, WebSockets/SSE, or debounced events (`~0%` idle CPU).
4. [ ] **No `O(N^2)` or Full-File Buffering:** Lists `>100` items are virtualized; large files/streams are chunked; DB queries use indexes + keyset pagination (verified via `EXPLAIN QUERY PLAN`).
5. [ ] **No Redundant Work:** Concurrent identical fetches are coalesced (Singleflight); blobs are hash-deduplicated; heavy modules are code-split/lazy-loaded.
6. [ ] **Lean Asset Footprint:** Thumbnails/images are viewport-downsampled (WebP/AVIF); text archives use Zstd; desktop apps avoid unnecessary Electron bloat.
7. [ ] **Graceful Degradation:** Network code enforces timeouts, exponential backoff with jitter, circuit breakers, and offline-first local cache fallback.
