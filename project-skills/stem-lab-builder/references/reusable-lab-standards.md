# Universal STEM/EE Simulation & Animation Standards

Apply these criteria to **every** new simulation or animation in `EE STEM Lab` so device models, visualizers, and UI shells are reusable across future topics.

## 1. Multi-View Visual Modes (3D + 2D + X-Ray / Cross-Section)
- **HTML Outer Shell + Progressive 3D (`Three.js`):** Load `/shared/threejs/three.module.min.js` when served via `ee-lab web` (`http://`) for an interactive **rotatable 3D model** (drag/touch/wheel spherical orbit, preset camera angles, auto-rotate toggle, reset view); degrade cleanly to 2D `<canvas>` on `file://`.
- **X-Ray, Cutaway & Cross-Section Views:** Provide view toggles (Solid / X-Ray Translucent / Cutaway / 2D Cross-Section) so learners can inspect internal barriers, depletion widths, fields, channels, or wave fronts without obstruction.
- **Interactive Diagrams & Schematics:** Pair physical views with a live schematic/free-body/system diagram (`schemdraw` SVG via `/api/...` + inline vector fallback) and synchronized curve/plot tracer (`ctx.clip()`, hover probe, load line / transfer curve).

## 2. Interactive Guided Theory ("How It Works")
- **Synchronized Step-by-Step Walkthrough:** Include a "How It Works" mode that steps through operating regimes or physical stages, highlighting the active region in 3D/2D, plotting the corresponding point on the curve, rendering the active equation in `KaTeX`, and citing grounded `RAG Manager` textbook `xref_id` chunks.
- **Physics Honesty:** Zero carrier/particle drift in inactive/cutoff states; exact limiting-case & boundary handling (e.g., saturation clamping, triode quadratic roots, polarity sign inversion for complementary devices).

## 3. Strict Reusability Across Future Topics
- **Decouple Data, Solver & View:** Keep device/system definitions in declarative JSON/ES modules (`web/lib/` + `src/ee_stem_lab/`) with a unified parameter/regime/readout contract so future compound labs (amplifiers, CMOS gates, converters, coupled oscillators) import existing components directly instead of duplicating code.

## 4. Lateral QOL & Accessibility Polish
- `Auto / Light / Dark` M3 theme switcher (`.theme-switching`), `0.25×`–`2.00×` animation speed, `Play/Pause`, `prefers-reduced-motion`, `Reset Defaults`, URL/JSON preset import-export, `Copy JSON / CLI`, optional WebCodecs MP4 capture (`/shared/mp4-muxer/mp4-muxer.mjs`), and keyboard/ARIA parity.
