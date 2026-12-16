# Network, Sync & Multi-Cloud Routing

Load when building or optimizing multi-cloud managers (GDrive, Mega, Telegram, YouTube), sync engines, API clients, or feed/catalog fetchers.

## 1. Multi-Cloud VFS & Streaming (rclone Pattern)

- **VFS Layer + Metadata Dir Cache:** Cache remote directory trees locally in SQLite/memory with TTLs so browsing folders is instantaneous without round-trips.
- **Adaptive HTTP `Range` Chunking:** Never download a multi-GB file to inspect headers or seek to minute 40. Request exact byte ranges (`Range: bytes=0-1048575`) and grow chunk size exponentially only during sustained sequential reads.
- **Separated Worker Pools:** Isolate read and write worker pools so heavy uploads never starve interactive directory listings or playback reads.
- **Server-Side Transfers:** When source and destination share a cloud provider, invoke provider server-side copy/move APIs instead of downloading and re-uploading through the client.

## 2. Caching, Coalescing & Resilience

- **Singleflight Request Deduplication:** If multiple UI widgets request the same folder listing, metadata, or cover art concurrently, execute **1 network call** and share its promise/result across all callers.
- **SWR (Stale-While-Revalidate) + `ETag`:** Render cached local SQLite metadata at `0 ms`, revalidate quietly in the background using `ETag` / `If-None-Match` (`304 Not Modified`), and patch the UI only when diffs exist.
- **Per-Host Rate Limiting & Circuit Breakers:** Maintain independent token-bucket rate limiters per host/provider (e.g., GDrive API vs. Telegram MTProto vs. scraper target) plus circuit breakers that temporarily trip on sustained failures instead of hammering down hosts.
- **Connection Reuse & Backoff:** Reuse TLS sockets via HTTP/2 or HTTP/3 connection pooling; enforce strict request timeouts, exponential backoff with jitter, and offline-first local cache fallback.
