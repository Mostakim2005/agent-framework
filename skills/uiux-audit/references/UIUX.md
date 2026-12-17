# UI/UX Parity & Ergonomics Audit Framework (`UIUX.md`)

> **Purpose:** The sole canonical UI/UX surface, layout, design-system, contrast, accessibility (keyboard/ARIA/motion), and ergonomics audit framework — designed to pair cleanly with `AGENTS.md` and `AUDITS.md` (which covers backend, logic, security, concurrency, data safety, and architecture with zero UI duplication). Hand this file to any AI coding agent to evaluate interactive software across desktop, mobile, web, or host-extension platforms, score every capability from live code, and distinguish required upgrades from legitimate waivers.

## Part 1: AI Agent Execution Protocol & Feasibility Rubric

When invoked on any repository (e.g., *"Run `UIUX.md` against this repo"* or *"Run Modules U1–U5 from `UIUX.md`"*), the AI coding agent must:

1. **Detect Target Platform First:** Inspect build configs, source files, and UI frameworks to identify native platform idioms (desktop window/tray/panel, mobile screen/FAB/bottom sheet, web app/drawer/dialog, or host-extension surfaces). Map every agnostic primitive below to its idiomatic target equivalent without importing alien patterns.
2. **Pre-Audit Waiver & Decision Scan (Respect Recorded Choices):** Read `docs/DECISIONS_AND_TRAPS.md` and `docs/PRODUCT.md` directly first. Honor existing trap invariants and previously recorded waivers (`N/A — Conflicting`, `N/A — Cumbersome`) so repeat audits never re-propose already-waived chrome unless live code drifted.
3. **Audit Live Code, Not Just Docs:** Inspect actual layouts, stylesheets, tokens, and event handlers—never trust `README.md` or specs without source verification.
4. **Apply the 3-Gate Feasibility Test & Intent-vs-Surface Check Before Recommending:** Separate the user's underlying intention (`docs/PRODUCT.md`) from the current UI chrome—check whether a simpler, lower-friction interaction or surface achieves the exact same intent with fewer moving parts, and ensure every parity upgrade reduces friction rather than adding redundant chrome.

### 1.1 Five-State Verdict Taxonomy

Every checklist item (`U1.1`–`U10.3`) receives exactly one status in the **Coverage Ledger**:

| Status | Meaning | Required Agent Action |
| :--- | :--- | :--- |
| **`Present`** | Implemented, wired to real state, and meets baseline polish criteria. | Cite `path/to/file.ext :: symbolName`; note minor polish tips only if high-value. |
| **`Partial`** | Surface exists but lacks parity polish (missing keyboard support, hardcoded colors, no empty state, or undocumented). | Cite exact gap, `path/to/file.ext :: symbolName`, and concrete upgrade step. |
| **`Missing (Required)`** | Absent, and adding it passes all 3 Feasibility Gates without harming ergonomics. | Propose exact placement, interaction contract, and implementation target. |
| **`N/A — Conflicting`** | Adding the surface conflicts with the host platform, user workflow, or core architecture (e.g., permanent footer bar on a full-screen canvas). | State the concrete conflict; propose the lightest fallback if needed and log as a decision/waiver on closure. |
| **`N/A — Cumbersome`** | Technically possible, but adds clutter or friction outweighing user value (e.g., persistent sidebar for a single-action utility). | Justify why a lighter surface (dialog, menu, toggle) wins and log as a decision/waiver on closure. |

### 1.2 Universal Baseline vs. 3-Gate Feasibility Rubric

Default posture is **Universal Parity** *unless* a surface fails one of the three gates:

1. **Frequency Gate:** Will a user trigger or inspect this surface at least once per typical session? *(If no, demote from persistent chrome to the command launcher or Settings.)*
2. **Cognitive Load Gate:** Does adding this surface reduce clicks/friction, or duplicate an adjacent control with identical scope? *(Avoid duplicate same-scope controls on one screen.)*
3. **Viewport & Ergonomics Gate:** Does the surface respect narrow viewports, touch targets (`>= 44x44 px`), screen readers, and `prefers-reduced-motion` without crowding primary content?

### 1.3 Standard Output Format (`Downloads\` Patch-Ready Report & Closure Loop)

Save the report directly to `%USERPROFILE%\Downloads\<Repo Title Case> - UIUX Audit.md` (or `<Repo Title Case> - UIUX Audit (<Scope>).md`, preserving exact upstream fork casing) with full git-patch readiness:

1. **Metadata Header:** Repository, Branch, Commit SHA, and Detected Platform/Framework.
2. **Coverage Ledger Table:** `Module ID` | `Feature` | `Status` | `Feasibility Verdict` | `Exact File & Symbol (path/to/file.ext :: symbolName)` | `Actionable Fix / Patch Spec` (plus files inspected/skipped).
3. **Systemic Design Gaps:** Consolidated token, contrast, overflow/z-index, motion, keyboard, and a11y gaps with exact `path/to/file.ext :: symbolName` anchors.
4. **Unified `Phase 1–4` Execution Plan** (aligned identically with `AUDITS.md` Module 14 for seamless combined runs):
   * **Phase 1 — Stability, Entry-Point & Safety Guardrails:** Primary launch parity (`U1`), close-protection (`U2.3`), and destructive-action confirmation/undo guardrails (`U9.4`).
   * **Phase 2 — Token Hygiene, Cleanup & Core Parity:** Semantic design tokens (`U7.1`), settings/reset portability (`U5`), and command/action deduplication.
   * **Phase 3 — Visual Systems, Surfaces, Motion & Accessibility:** Light/Dark contrast (`U7.2`), elevation/overflow discipline (`U7.5`), contextual/loading/empty states (`U3`, `U8`), reduced-motion, and keyboard/ARIA (`U9`).
   * **Phase 4 — Automation Hooks, Living Docs & Lateral Upgrades:** Deep-link/CLI triggers (`U1.5`), `README.md` + `docs/` sync (`U10`), and cherry-picked Part 3 lateral upgrades.
5. **Post-Audit Closure Loop:** When implementing audit fixes, record accepted `N/A — Conflicting` / `N/A — Cumbersome` waivers as decision entries in `docs/DECISIONS_AND_TRAPS.md`, subtle CSS/focus/theme landmines as trap entries (plus 1-line warning in root `AGENTS.md`), UI tests in `docs/PRODUCT.md` (`Verified By:`), and deferred enhancements in Wishlist.

---

## Part 2: Platform-Agnostic UI/UX Parity Checklist (Modules U1–U10)

### Module U1: Primary Entry Points & Launch Surfaces

- [ ] **U1.1 Global Launch Control (Rail / App Bar / FAB / Tray):** Exposes one unmistakable primary icon/button with a concise tooltip/label to open or toggle the main surface.
- [ ] **U1.2 Toggle & Active-State Sync:** Re-activating the launch control when open either focuses or cleanly toggles it closed, updating its active/pressed state.
- [ ] **U1.3 Command Registry Coverage:** Every user-facing action (open UI, quick-add, toggle view, sync/refresh, focus search, undo) is registered as a searchable verb-first command.
- [ ] **U1.4 Optional Chrome Declutter Setting:** Users can hide persistent launch chrome (rail icon, tray, toolbar button) in Settings when preferring keyboard-only invocation.
- [ ] **U1.5 Deep-Link / Protocol Hook:** Supports URI, route, or CLI launch triggers so users and automation scripts can jump straight to views or actions.

### Module U2: Persistent & Workspace Views

- [ ] **U2.1 Dedicated Workspace View:** Complex or multi-step workflows use a persistent sidebar, drawer, tab, or main workspace instead of trapping sessions in ephemeral modals.
- [ ] **U2.2 Single-Instance Deduplication:** Re-opening a persistent view focuses the existing pane/window/tab rather than spawning duplicates.
- [ ] **U2.3 Close-Protection / Pinning:** Long-lived dashboards or dirty editors support pinning or unsaved-work guards against accidental dismissal.
- [ ] **U2.4 View-Mode Flexibility:** Adapts cleanly across narrow/compact panes (sidebars, split views, portrait) and wide desktop layouts.

### Module U3: Transient & Contextual Surfaces

- [ ] **U3.1 Purpose-Built Modals / Sheets:** Focused tasks (create/edit, preview before commit, import/export) use scoped dialogs/sheets with clear headers, labeled inputs, and separated primary/secondary footer actions.
- [ ] **U3.2 Contextual Menus (Right-Click / Long-Press / Overflow):** Exposes grouped, icon-labeled context menus on items/selections paired with a visible overflow trigger (`⋮`) for touch and pointer discoverability.
- [ ] **U3.3 Fuzzy Quick-Picker / Command Launcher:** Selection lists exceeding ~10 items (or global action launchers) provide keyboard-driven fuzzy filtering rather than raw scrolling.
- [ ] **U3.4 Non-Blocking Tooltips & Popovers:** Icon-only controls carry accessible labels and hover/focus tooltips showing action name plus shortcut when bound.

### Module U4: Ambient Telemetry & Status Surfaces

- [ ] **U4.1 Glanceable Status Indicator:** Background services, sync engines, counters, or mode tools expose a compact low-noise status pill (e.g., `● Ready`, `3 Active`, `Synced`).
- [ ] **U4.2 Click-to-Act Status Surface:** Activating the status indicator performs a useful action (opens quick popover, toggles view, refreshes, or shows diagnostics) instead of acting as dead text.
- [ ] **U4.3 Redundant Visual State Encoding:** Pairs color with shape, icon, or text (never color alone) across Idle, Running, Warning, and Error states.

### Module U5: Configuration & Discoverability

- [ ] **U5.1 Dedicated Settings Surface:** Centralizes toggles, defaults, appearance options, and diagnostics in a dedicated Settings screen or tab.
- [ ] **U5.2 Grouped Sections & Plain-Language Descriptions:** Groups settings logically (General, Appearance, Behavior, Advanced/Danger Zone) with 1-sentence user-facing descriptions.
- [ ] **U5.3 Reset-to-Defaults & Config Portability:** Includes a guarded "Reset to defaults" action and portable JSON export/import for non-trivial configs.
- [ ] **U5.4 First-Run Onboarding & Empty States:** Zero-data views show a calm, actionable empty state (icon + 1-line explanation + primary CTA) instead of a blank screen.

### Module U6: Inline & Embedded Content Surfaces

- [ ] **U6.1 Embedded Interactive Cards / Widgets:** Content-enriching surfaces render clean inline previews/cards with hover/focus affordances and graceful offline/missing-data fallbacks.
- [ ] **U6.2 Contextual Floating Toolbars:** Selection- or canvas-based editors position compact floating bars near selections without obscuring primary work.
- [ ] **U6.3 Quick-Look / Lightbox Preview:** Media or file browsers support instant preview (`Space` or click) with `Esc` dismissal preserving scroll position.

### Module U7: Visual Design System & Theming

*(Pair with `modern-web-guidance` / `impeccable` skills and `skills/uiux-audit/references/` when available for deep CSS/a11y craft.)*

- [ ] **U7.1 Semantic Design Tokens (Zero Hardcoded Color Leaks):** Derive colors from semantic surface, text, border, and accent tokens (reusing `%LOCALAPPDATA%\SharedLibraries` base tokens where applicable).
- [ ] **U7.2 Light & Dark Theme Parity (WCAG AA):** Maintain `>= 4.5:1` text and `>= 3:1` control/icon contrast across badges, pills, disabled states, and translucent surfaces in both themes.
- [ ] **U7.3 Visual & Icon Consistency:** Consistent spacing/typographic hierarchy and one coherent SVG icon family (`currentColor`).
- [ ] **U7.4 Z-Index & Overflow Discipline:** Strict elevation ladder (`base -> sticky -> floating -> popover/menu -> dialog -> toast`) with zero clipped popovers or horizontal overflow.

### Module U8: Interactive Polish, Motion & Feedback

- [ ] **U8.1 Motion & Reduced-Motion Compliance:** Crisp transitions that honor `prefers-reduced-motion: reduce`.
- [ ] **U8.2 Actionable Feedback & Async States:** Plain-language toasts/snackbars (pairing destructive/batch edits with **Undo** or preview) and non-blocking loading states for operations `> 200 ms`.
- [ ] **U8.3 Progressive Disclosure & List Controls:** Fold advanced options behind labeled Show/Hide toggles; lists `> ~8` items provide search, filter reset, and sort indicators.

### Module U9: Safety Guardrails, Keyboard & Accessibility (a11y)

- [ ] **U9.1 Keyboard & Focus Ergonomics:** Full keyboard navigation (`Tab`, `Arrow`, `Enter`/`Space`, `Esc` with focus restoration) and visible `:focus-visible` rings.
- [ ] **U9.2 Semantic Controls & Touch Targets:** Native interactive controls with accessible names/ARIA states, `>= 44x44 px` touch targets, and no hover-only critical actions.
- [ ] **U9.3 Destructive-Action Guardrails:** Guard delete, reset, unlink, or overwrite actions with a themed Confirmation Dialog (naming exact target and impact) or reversible Preview + Undo—never raw blocking `alert()`/`confirm()`.

### Module U10: Documentation, Test & Agent Guardrail Parity

- [ ] **U10.1 `README.md` UI Surface Inventory:** Documents shipped launch controls, views, dialogs, commands, status indicators, context menus, and settings accurately.
- [ ] **U10.2 Living Docs & Anchor Parity (`PRODUCT.md` & `ARCHITECTURE.md`):** Keeps active features (`Verified By:` UI/E2E or smoke tests) synchronized with `ARCHITECTURE.md` flows and optional `path/to/file.ext :: symbolName` anchors.
- [ ] **U10.3 Agent Guardrails (`AGENTS.md` & `DECISIONS_AND_TRAPS.md`):** Captures UI invariants (traps) and intentional surface waivers (decisions) so future sessions never regress parity.

---

## Part 3: Lateral & Ideal UI/UX Additions

Seven high-leverage cross-platform patterns to consider during Path B planning or Phase 4 upgrades:

1. **Unified Action Registry:** Define each action once (ID, verb-first label, icon, shortcut, visibility predicate, handler) and bind launch chrome, command palette, toolbars, and context menus from one source of truth.
2. **Empty / Loading / Error State Triad:** Implement all three non-happy states on every dynamic view with direct recovery (`Create first item`, `Skeleton`, `Retry + Copy error details`).
3. **Plan -> Preview -> Commit Safety Flow:** Show a concise diff/preview dialog before bulk edits, migrations, or layout mutations, paired with Undo.
4. **Density Mode Toggle (Comfortable vs. Compact):** Offer a single density switch tightening row/card padding by ~25% for power users and narrow panes.
5. **In-View Keyboard Cheat-Sheet (`?` Overlay):** Open a minimal shortcut legend on `?` so keyboard ergonomics are self-discoverable.
6. **Shared Baseline Token & Accessibility Layer:** Reuse a compact base stylesheet enforcing reduced-motion rules, `:focus-visible` rings, and semantic surface/text/border tokens across projects.
7. **Feasibility-Gated Parity (Anti-Bloat Guard):** Explicitly record `N/A — Conflicting` and `N/A — Cumbersome` waivers in `docs/DECISIONS_AND_TRAPS.md` so parity never bloats a focused tool.
