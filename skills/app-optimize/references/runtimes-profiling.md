# Runtime Profiling & Hot-Path Idioms

Always **Step 1: Detect the repo's actual runtime/toolchain** from manifests (`go.mod`, `pyproject.toml`, `package.json`, `build.gradle.kts`, `*.csproj`, `ci.yml`) before running profilers or emitting language features. Apply hot-path rules only to **measured bottlenecks or large datasets**—keep cold paths simple and readable.

## 1. Go (Desktop Daemons, Multi-Cloud, CLIs)
- **Profile:** `go test -bench=. -benchmem -cpuprofile=cpu.out` and escape analysis `go build -gcflags="-m"`.
- **Hot-Path Rules:**
  - Bound goroutine fan-out with `errgroup.SetLimit` or fixed worker pools (never unbounded `go func()` per file/URL).
  - Pre-allocate slices (`make([]T, 0, n)`), reuse temporary buffers via `sync.Pool`, align struct fields (largest to smallest) on high-volume structs.
  - Enable Profile-Guided Optimization (`default.pgo`) on release builds when a representative CPU profile is available.

## 2. Python (Local Services, Scrapers, Data Pipelines)
- **Profile:** Detect Python version first. Use stdlib `cProfile` + `tracemalloc`, `pytest-benchmark`, or `scalene` (use stdlib `profiling.sampling` only if the repo runs Python 3.15+).
- **Hot-Path Rules:**
  - Keep pure-Python row loops out of large-dataset hot paths; use streaming generators and `@dataclass(slots=True)` for high-count objects.
  - Offload parsing/filtering/indexing to C-backed engines already appropriate to the project (`sqlite3`, `orjson`, `selectolax`/`lxml`). Reach for heavy engines (`Polars`, `DuckDB`, `NumPy`) **only** when data scale justifies the external dependency.
  - Use `asyncio` with pooled `httpx`/`aiohttp` clients for concurrent network/scraping workloads.

## 3. TypeScript & Decoupled Local Web GUIs
- **Profile:** `tsc --noEmit`, `mitata` micro-benchmarks, `node --cpu-prof`, and Chrome DevTools Performance / Memory traces (pair with `chrome-devtools`, `debug-optimize-lcp`, `memory-leak-debugging`).
- **Architecture:** Avoid Electron RAM bloat (`400+ MB`)—prefer a decoupled local Go/Python server + system browser, or thin `WebView2`/`Neutralinojs` shell (`30–80 MB`).
- **Hot-Path Rules:** Avoid chained `.map().filter().reduce()` inside measured hot loops or large arrays (`>10k` items); use `TypedArrays`, monomorphic object shapes, and `Transferable` buffers with Web Workers.

## 4. Kotlin / Android
- **Profile:** Enable `StrictMode` in debug builds to catch main-thread disk/network calls immediately; capture **Perfetto** traces and run **Jetpack Macrobenchmark** for startup/scroll jank.
- **Hot-Path & Lifecycle Rules:**
  - Move all SQLite, file I/O, and parsing to `Dispatchers.IO`; heavy CPU compute to `Dispatchers.Default`.
  - Use **Coil** or **Glide** with hardware bitmaps, explicit target sizing, and bounded memory/disk caches; never hold `Activity`/`View` references in long-lived objects.
  - Generate **Baseline Profiles** and enable **R8** for release builds.
  - Batch background syncs via **WorkManager** with network/charging constraints—never persistent wake-locks or polling services.

## 5. C# / .NET
- **Profile:** `dotnet run -c Release` with `BenchmarkDotNet` (`[MemoryDiagnoser]`).
- **Hot-Path Rules:** Avoid hot-path `Substring`, allocating LINQ chains, and runtime reflection; use `Span<T>` / `ReadOnlySpan<T>`, `ArrayPool<T>`, `ValueTask`, Source Generators, and Native AOT-compatible patterns where applicable.
