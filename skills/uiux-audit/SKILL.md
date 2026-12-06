---
name: uiux-audit
description: >-
  Use whenever building, editing, or reviewing any UI/UX surface (desktop, web, mobile, or
  extension), or when asked for an interface craft/polish critique, design-system/contrast
  parity check, color palette/tokens, typography, UX writing/microcopy, layout/RTL, motion
  polish, WCAG 2.2 accessibility audit, or UIUX.md run. Supports silent Build-Time Craft Mode
  (loading 1-2 relevant references/<domain>/GUIDE.md sheets) and full Audit Mode (U1-U10 parity
  reports to Downloads\). Do NOT use for backend logic, security, or perf audits (use code-audit).
---

# Unified UI/UX Parity & Interface Craft Audit Skill (`uiux-audit`)

Combines the structural **U1–U10 Surface Parity & 3-Gate Feasibility Framework** (`%USERPROFILE%\.agent-framework\UIUX.md`) with on-demand **Deep Interface Craft Playbooks** (`references/<domain>/`) derived from the `interfaces` skill suite.

## 1. Surface Parity Module Index (`UIUX.md` — Slice Only What You Need)

| Module | Surface / Capability Scope |
| :--- | :--- |
| **Part 1** | Execution Protocol, 5-State Verdict Taxonomy (`Present` / `Partial` / `Missing` / `N/A — Conflicting` / `N/A — Cumbersome`), & 3-Gate Feasibility Rubric |
| **Module U1** | Primary Entry Points & Launch Surfaces (rail/tray/FAB, active sync, command registry, deep-links) |
| **Module U2** | Persistent & Workspace Views (single-instance deduplication, pinning/dirty guards, compact/wide layouts) |
| **Module U3** | Transient & Contextual Surfaces (modals/sheets, context menus + `⋮` overflow, fuzzy quick-picker, tooltips) |
| **Module U4** | Ambient Telemetry & Status Surfaces (glanceable status, click-to-act, shape+icon+color encoding) |
| **Module U5** | Configuration & Discoverability (Settings grouping, plain descriptions, reset/import/export, empty states) |
| **Module U6** | Inline & Embedded Content Surfaces (cards/widgets, floating selection toolbars, quick-look preview) |
| **Module U7** | Visual Design System & Theming (zero raw color leaks, WCAG AA `>= 4.5:1` Light/Dark parity, SVG icons, z-index ladder) |
| **Module U8** | Interactive Polish, Motion & Feedback (`120–220ms` transitions, reduced-motion, undo toasts, skeletons, Show/Hide toggles) |
| **Module U9** | Safety Guardrails, Keyboard & Accessibility (`Tab`/arrow/`Esc` focus rings, native ARIA controls, themed destructive dialogs, `44x44px` touch) |
| **Module U10** | Documentation, Test & Guardrail Parity (`README.md` inventory, `PRODUCT.md` & `ARCHITECTURE.md` `Verified By:` / `::` anchors, waivers & traps) |
| **Part 3** | Lateral & Ideal UI/UX Additions (Unified Action Registry, Empty/Loading/Error Triad, Plan->Preview->Commit, Density Toggle, `?` Cheat-Sheet) |

## 2. Deep Interface Craft References (`references/` — Load On Demand)

- **Build-Time Craft Mode vs. Audit Mode:** When **building or editing** a UI surface, load only the 1–2 relevant `references/<domain>/GUIDE.md` sheets silently as craft guardrails—do **not** run a full U1–U10 audit or write a `Downloads\` report. Run full **Audit Mode** (`UIUX.md` + `Downloads\` report) only when explicitly asked to audit or review.

When auditing or fixing craft details, inspect domains in foundational order so structural failures are not hidden by polish. Load **only** the matching `GUIDE.md` and specific topic sheets needed for the task:

| Order | Domain | Entry Guide | Deep Topic Sheets (`references/<domain>/`) |
| :---: | :--- | :--- | :--- |
| **1** | **Accessibility** | `references/accessibility/GUIDE.md` | `focus-and-keyboard.md`, `semantics-and-aria.md`, `forms.md`, `hit-areas.md`, `screen-readers.md`, `motion-and-zoom.md` |
| **2** | **Layout** | `references/layout/GUIDE.md` | `grouping-and-alignment.md`, `spacing-and-adaptivity.md` |
| **3** | **Writing** | `references/writing/GUIDE.md` | `patterns.md` |
| **4** | **Typography** | `references/typography/GUIDE.md` | `choosing-fonts.md`, `spacing-and-sizing.md`, `wrapping-and-punctuation.md`, `details-and-accessibility.md`, `variable-fonts-and-opentype.md`, `css-cheat-sheet.md` |
| **5** | **Colors** | `references/colors/GUIDE.md` | `contrast.md`, `color-usage.md`, `palette-generation.md`, `palette-structure.md`, `token-naming.md`, `color-formats.md` |
| **6** | **UI Polish & Motion** | `references/ui/GUIDE.md` | `surfaces.md`, `icons.md`, `icon-transitions.md`, `animations.md`, `enter-exit.md`, `performance.md` |

## 3. Severity Escalation Triggers & Cheaper-Fix Ladder

### Automatic `HIGH` Escalation Triggers (Never Averaged Down)
Any confirmed occurrence of the following is `HIGH` severity on sight, regardless of how minor the surface is:
- Interactive control with no accessible name.
- Keyboard-reachable control with no visible focus indicator.
- Control or path reachable by pointer but not by keyboard.
- Motion or auto-playing content that ignores `prefers-reduced-motion`.
- Content or control clipped, overlapped, or unreachable at `320px` width or `200%` zoom.
- Body or control text whose rendered contrast pair fails its required WCAG ratio.
- State or meaning carried by color alone.
- Destructive action with no confirmation, undo, or distinct treatment.
- Truncated content with no way to reach the full value.
- Content or control reachable only past a scroll edge or behind a disclosure with no visible cue.
- Error message that names no way to recover from it.
- Semantic color used against its meaning (e.g., danger hue on a non-destructive action).
- State change carried by motion alone, leaving no color, icon, or label when animation is disabled.

### Prefer the Cheaper Fix (Apply Earliest Working Step)
*(Always separate user intent in `docs/PRODUCT.md` from the current UI surface—check if a simpler, lower-friction interaction satisfies the same intent before polishing complex chrome.)*
1. **Delete** — remove redundant wrappers, decorative separators space can carry, high-frequency animations, or redundant ARIA on native elements.
2. **Use the platform** — native HTML/OS controls and native focus rings over custom rebuilds.
3. **Reuse what the project has** — existing design tokens, spacing steps, and motion curves before adding new ones.
4. **Correct the value** — fix the exact contrast pair, radius, easing, or gap using the domain reference sheet.
5. **Add** — only introduce a new token, wrapper, media query, or ARIA attribute when steps 1–4 cannot solve it.

## 4. Execution Procedure

1. **Resolve Scope & Load Only Requested Sections (Save Context):**
   - State the resolved scope (screen, flow, diff, or full app), covering empty, loading, error, and narrow-width states where they exist. If target screens, Audit vs. Craft mode, or UX trade-offs are ambiguous, confirm via `skills/interactive-gate/SKILL.md` (`ask_question` with `is_multi_select: true`).
   - Compute live line offsets dynamically in `%USERPROFILE%\.agent-framework\UIUX.md`:
     `Select-String -Pattern '^##|^### Module U' "$env:USERPROFILE\.agent-framework\UIUX.md"` (or `grep -n "^##\|^### Module U"`).
   - Read `## Part 1` plus **only** the requested `Module U*` / `Part 3` slices, and load matching `references/<domain>/` guides on demand.
2. **Recon Stack, Platform & Recorded Waivers:**
   - Identify the native UI host (desktop/tray, web, mobile, extension), framework, styling system, and existing design tokens. Write every fix in the project's own idiom.
   - Read `docs/DECISIONS_AND_TRAPS.md` and `docs/PRODUCT.md` directly in the target repo so recorded waivers (`N/A — Cumbersome`, `N/A — Conflicting`) and traps are respected rather than re-flagged.
3. **Evidence-First Evaluation & Consolidation:**
   - Score surfaces through the **Frequency**, **Cognitive Load**, and **Viewport & Ergonomics** gates from live source/CSS.
   - **Evidence, not taste:** Leave deliberate documented style choices alone; press hard on escalation triggers and rule violations. Cite exact `path/to/file.ext :: symbolName` anchors. Never claim a visual/runtime finding from source alone — mark unrun checks **Not verified**.
   - **Consolidate systemic findings:** One root cause = one finding listing all affected locations; shared token/component fixes outrank leaf fixes.
   - **Read-only by default:** Do not mutate source during a review unless the user explicitly asks to implement the fixes.
4. **Patch-Ready Output (`Downloads\` Only):**
   - Save directly to `%USERPROFILE%\Downloads\<Repo Title Case> - UIUX Audit.md` (or scoped variant; never leave inside the repo).
   - Include: Metadata Header, Coverage Ledger Table with `path/to/file.ext :: symbolName` anchors, Triggered `HIGH` / Systemic Design Gaps (ranked by severity then reach), and the unified `Phase 1–4` Execution Plan (aligned with `code-audit`).
5. **Post-Audit Closure Loop (When Implementing Fixes):**
   - Log accepted `N/A — Conflicting` / `N/A — Cumbersome` waivers as decision entries in `docs/DECISIONS_AND_TRAPS.md`, subtle CSS/focus traps as trap entries (+ 1-line warning in root `AGENTS.md`), UI verification in `docs/PRODUCT.md` (`Verified By:`), and deferred Part 3 ideas in `docs/PRODUCT.md` Wishlist.
