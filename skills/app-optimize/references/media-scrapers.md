# Media Players, Image Viewers & Scrapers

Load when building or optimizing audio/video players, comic/manga readers, image galleries, or link/catalog scrapers.

## 1. Video & Audio Pipelines (mpv / Foobar2000 Pattern)

- **Hardware Video Decoding + Zero-Copy Surface:** Offload decoding to GPU (`MediaCodec` on Android; `D3D11VA` / `DXVA2` on Windows) and render frames directly from decoder to display surface without copying uncompressed frames through CPU RAM.
- **Split Audio Index + Lazy Art:** Index audio tags once into SQLite (FTS5 for instant search). Extract album art lazily at thumbnail resolution and cache by album content hash—never parse ID3/FLAC tags or full-res cover art on startup.
- **Bounded Demuxing:** Stream media through fixed-size ring buffers; never buffer entire tracks or videos in RAM.

## 2. Comic / Manga & Image Viewers (Mihon Pattern)

- **Sliding-Window Preloader:** Preload `current + 2` pages ahead on a background queue and immediately evict `current - 2` from RAM.
- **Viewport-Matched Downsampling:** Decode images at exact viewport dimensions (`inSampleSize` / explicit target sizing) so a 4000x6000 page never expands into a ~96 MB uncompressed bitmap in RAM.
- **Thumbnail Format & Caps:** Transcode cached thumbnails to WebP or AVIF under a strict bounded LRU disk/memory cap.

## 3. Lightweight Scrapers (yt-dlp Pattern)

- **Streaming Parsers First:** Use lightweight CSS/DOM/JSON stream parsers (`selectolax`, `lxml`, Go `net/html`, `encoding/json` decoder) instead of launching headless Chromium unless JavaScript execution is strictly unavoidable.
- **Respect Host Limits:** Pair scrapers with per-host token-bucket rate limiters, connection pooling, `ETag`/conditional requests, and bounded concurrency (see `references/network-sync.md`).
