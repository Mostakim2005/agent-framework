# UI, Canvas & Rendering Performance

Load when building or optimizing lists `>100` items, live diagram/STEM editors, WPM/typing apps, real-time dashboards, or desktop/web UI responsiveness.

*(Scope boundary: CSS transition specificity, `will-change`, and compositing details live in `skills/uiux-audit/references/ui/performance.md` and `modern-web-guidance`—cross-reference rather than duplicating.)*

## 1. DOM & List Hygiene

- **Windowing / List Virtualization:** Never mount `>100` rows (songs, clips, cloud files, logs) into the DOM/UI tree. Render only the **15–30 visible rows** plus a ~5-row overscan buffer (`TanStack Virtual` or custom recycler).
- **Off-Screen Skipping:** Use CSS `content-visibility: auto` for long non-virtualized document sections; animate only GPU-composited `transform` and `opacity` to prevent layout thrashing.
- **Code-Splitting:** Dynamically `import()` heavy views/renderers (Mermaid, KaTeX/math, PDF viewers, editors) so cold startup stays `< 1,000 ms`.

## 2. Event-Driven Hooks, Debouncing & Coalescing

- **Zero-Polling Idle (`0.0%` CPU):** Never poll clipboard, filesystem, or playback state in a tight timer/loop. Subscribe to OS-native hooks (`AddClipboardFormatListener` on Windows; `ReadDirectoryChangesW` / `inotify` / `FSEvents` for file watchers).
- **Debounce + Cancel In-Flight Work:** Debounce live search and diagram/Markdown preview by `150–250 ms` and cancel superseded renders via `AbortController` or cancellation tokens.
- **Coalesce Rapid Writes:** Batch bursts of rapid file/DB saves into a single coalesced write.
- **Incremental / Dirty-Region Updates:** Re-parse only the edited Markdown block; redraw only the dirty canvas region or changed graph node.

## 3. Heavy Compute, Canvas & Hot Keystroke Paths

- **Off-Thread Layout & Math:** Run Mermaid layout, physics/STEM solvers, and heavy parsing inside **Web Workers** or **WASM** (passing buffers via `Transferable` objects). Cache parsed ASTs and rendered sub-diagram SVGs by content hash.
- **Canvas / WebGPU Over SVG DOM:** Render `>500–1,000` moving STEM particles, vectors, or waveforms on a single HTML5 Canvas or WebGPU surface rather than thousands of DOM/SVG nodes.
- **Zero-Allocation Keystroke Path (WPM / Editors):** Pre-render text lines and move a single GPU-composited caret (`transform: translate3d`)—never trigger full-tree framework re-renders on every keystroke.
- **Transport Efficiency:** Push compact deltas over **WebSockets** or **SSE** instead of REST polling; use binary `TypedArrays` or MessagePack for high-frequency simulation frames or audio waveforms.
