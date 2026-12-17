---
name: stem-lab-builder
description: >-
  Use when creating, modifying, or invoking interactive STEM/EE animations, curve tracers,
  schematics, or physics/chemistry/math visualizers in EE STEM Lab, or embedding RAG Manager
  textbook references and SharedLibraries (KaTeX, M3 tokens, Three.js, D3) into topic labs.
  Do NOT use for unrelated web apps or general Blender 3D modeling (use blender-core).
---

# EE STEM Lab Topic Builder (`stem-lab-builder`)

Build, extend, and launch modular STEM/EE simulations (`src/ee_stem_lab/` + `web/`) wired to local `SharedLibraries`, `schemdraw` schematics, and `RAG Manager` textbook citations.

## 1. Quick Launch & Ecosystem Resources
- **Repo & CLI:** Locate via `ecosystem_tool.py search eeStemLab` (`ee-lab` CLI, default port `8795`).
- **Serve All Labs + SharedLibraries:** `uv run ee-lab web --open` (serves `web/` at `http://127.0.0.1:8795/` and mounts `%LOCALAPPDATA%\SharedLibraries` at `/shared/`).
- **Available `/shared/` Assets:** `m3-tokens/m3-tokens.css`, `katex/katex.min.js` + `katex.min.css`, `threejs/`, `d3/`, `function-plot/`, `mathjs/`, `nerdamer/`, `lucide/`.
- **Book / Knowledge Citations:** Query `rag_search` (or `rag-manager search "<topic>" --fts-only --top-k 4` from the `RAG Manager` repo dir) to ground explanations with real book titles, page numbers, and `xref_id` anchors.

## 2. Standard 4-Part Topic Lab Contract
Reference implementation: `src/ee_stem_lab/transistor.py` + `web/transistor.html`.
- **Universal Multi-View & Reusability Standard:** Read [references/reusable-lab-standards.md](references/reusable-lab-standards.md) — every topic lab must support **rotatable 3D** (`three.module.min.js` over HTTP with 2D fallback on `file://`), **X-ray / cutaway / cross-section views**, an **interactive guided theory ("How It Works")** mode, **strictly reusable `web/lib/` + JSON modules**, and **lateral QOL** (`0.25×`–`2.00×` speed, JSON/URL presets, MP4 export via `mp4-muxer`).

1. **Pure Solver, Schematic & Headless Render (`src/ee_stem_lab/<topic>.py`):**
   - Frozen `@dataclass(frozen=True)` results with `.to_dict()`, full `pyright` type hints, and `ValueError` guards.
   - Shared `schemdraw.Drawing(show=False)` builder backing both `draw_<topic>_schematic(...)` and `render_<topic>_schematic_svg(...)` (`d.get_imagedata("svg")`).
   - Headless `matplotlib.use("Agg")` before `pyplot`, `plt.rcParams["text.usetex"] = False`, and `plt.close(fig)` inside `finally:`.
2. **CLI & Server Endpoints (`cli.py` + `web_server.py`):**
   - Expose `ee-lab <topic> ... [--schematic PATH] [--animate PATH] --json`.
   - Expose `/api/<topic>/...` JSON solver and `/api/<topic>/schematic` (`image/svg+xml`) routes in `web_server.py`.
3. **Interactive Offline-Safe Web Lab (`web/<topic>.html`):**
   - Include `<meta name="color-scheme" content="light dark">`, `color-scheme: light dark;`, `accent-color:`, `:focus-visible`, `prefers-reduced-motion`, and `aria-live="polite"`.
   - Add `Auto / Light / Dark` switcher with `.theme-switching`, `[hidden] { display: none !important; }`, and `.segmented button[aria-pressed="true"]:hover` placed **after** generic `button:hover`.
   - Load `/shared/m3-tokens/m3-tokens.css` and `/shared/katex/*` only when `location.protocol.startsWith("http")`, keeping inline M3 tokens + offline SVG/math fallbacks for `file://`.
   - Required controls: **Play/Pause**, **Animation Speed (`0.25×`–`2.00×`)**, **Regime Presets**, **Circuit/System Schematic (`schemdraw` SVG + offline fallback)**, **Governing Equations (`KaTeX`)**, **Theory & Book References (`RAG Manager` `xref_id`)**, and **Copy JSON / CLI**.
   - Canvas craft: `devicePixelRatio` scaling, dedicated Light/Dark semantic palettes (never reuse `accent` for solid blocks), `ctx.clip()` on plots, and zero carrier drift in inactive/cutoff states.
4. **Tests & Verification:**
   - Unit + `hypothesis` invariants in `tests/unit/test_<topic>.py`; CLI, API, and HTML token/offline checks in `tests/integration/test_<topic>_cli_and_web.py`.
   - Verify with `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`, `uv run pytest -v`, and `python scripts/validate-repo.py`.
