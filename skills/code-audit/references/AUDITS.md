# Modular Codebase Audit Framework (`AUDITS.md`)

A modular, agent-ready instruction set for performing thorough, candid **code, security, performance, data, architecture, and ecosystem** audits of any codebase (apps, plugins, extensions, CLIs, or libraries). Each module can be run **individually**, **in selected combinations** (e.g., *"Audit this repo using `AUDITS.md` Modules 1, 2, and 8"*), or **sequentially phase-by-phase** alongside `UIUX.md` without overlap. *(Scope boundary: UI layout, overflow/z-index, design tokens, Light/Dark WCAG contrast, motion, keyboard/focus, ARIA, and surface ergonomics live exclusively in `UIUX.md` / `uiux-audit` — never duplicated here.)*

## How to Invoke This Framework

* **Single-Module Deep Dive:** `"Audit this codebase using Module 2 of AUDITS.md."`
* **Targeted Subset:** `"Audit this codebase using Modules 1, 4, 8, and 11 of AUDITS.md."`
* **Phased Full Audit (Recommended for Large Repos):** `"Run AUDITS.md sequentially in batches: Phase A (Modules 1–5), Phase B (Modules 6–9), Phase C (Modules 10–13), then Module 14 for the handoff plan."`
* **Full Single-Pass Audit (Small Repos Only):** `"Audit this codebase using all modules in AUDITS.md."`

## Quick-Reference Module Index

| Module | Scope | Primary Focus |
| :--- | :--- | :--- |
| **Module 1** | Bugs, Concurrency & State | Logic bugs, edge cases, race conditions, state/logic overlaps |
| **Module 2** | Security, Isolation & Encryption | Attack surfaces, Cloudflare 6-phase verification, crypto, sandboxing, segmentation |
| **Module 3** | Performance & Memory Leaks | Event/listener leaks, render thrash, unbounded caches, I/O bottlenecks |
| **Module 4** | Data Integrity, Migrations & Backups | Atomic writes, schema migrations, round-trip fidelity, crash recovery |
| **Module 5** | Privacy, Offline-First & Network Hygiene | Hidden outbound calls, local-first resilience, log/API data-leak prevention |
| **Module 6** | Parity, Dead Code & Anchors | Doc/anchor/test parity (`Verified By:` + `file :: symbol`), stubs, stale code, ghost settings |
| **Module 7** | Testability, Logging & Diagnostics | Critical-path test coverage, structured logs, debug/diagnostic export modes |
| **Module 8** | Simplification & Intent-vs-Execution | Challenging execution methods against `PRODUCT.md` intent, deduplication, modularization |
| **Module 9** | Architecture & Robustness | Structural decisions, resilience, error boundaries, plugin-to-app readiness |
| **Module 10** | Automation & Agent Readiness | Headless core decoupling, CLI flags, JSON output, URI schemes, local API/MCP hooks |
| **Module 11** | OSS/Software Reuse & Hybrid Composition | Libraries/apps to adopt/fork/bridge/cherry-pick alongside targeted custom code |
| **Module 12** | Lateral Features & Ecosystem | Companion features, QoL upgrades, automatic "Ecosystem Ripple" completion |
| **Module 13** | Docs & Codebase ROI Audit | Value vs. maintenance, CI friction, complexity, and agent context cost (`Keep / Simplify / Defer / Drop`) |
| **Module 14** | Agent Handoff & Closure Loop | Unified `Phase 1–4` execution plan, verification checklist, and living-doc/test closure routing |

## Global Operating Rules (Apply to Every Module)

1. **Inspect Actual Implementation Only:** Read live source code, build configs, manifests, stylesheets, and tests. Never assume READMEs, comments, or specs are accurate.
2. **Pre-Audit Decision & Waiver Scan (Respect Recorded Choices):** Before hunting for missing features, UI surfaces, or OSS replacements, read `docs/DECISIONS_AND_TRAPS.md` and `docs/PRODUCT.md` directly. Honor recorded traps and intentional waivers (`N/A — Cumbersome`, `N/A — Conflicting`, rejected library swaps) instead of re-flagging them unless the live code violates the stated contract.
3. **Mandatory Coverage Ledger:** At the top of every audit report, include a concise **Coverage Ledger** listing: (a) every file/directory inspected, (b) files intentionally skipped (vendor/lockfiles/minified bundles), and (c) any areas that could not be inspected.
4. **Adversarial Verification & Priority-vs-Certainty Separation** (adapted from [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill)):
   * Attempt to **disprove** every candidate finding against the actual code path before reporting it.
   * Label every finding as either `confirmed` (proven by a complete, traceable code path) or `needs_validation` (a specific, source-grounded boundary hypothesis blocked by runtime/environment state).
   * Assign severity (`Critical`, `High`, `Medium`, `Low`, `Informational`) **only** to `confirmed` findings. `needs_validation` items receive no severity and must state the exact runtime condition or header/config to check.
5. **Zero Filler:** Skip praise, generic best-practice lectures, and vague advice. Every item must be specific, code-grounded, and practical.
6. **Mandatory Output Format (Git-Patch Compatible & `Downloads\` Output):**
   * Save clean, git-patch-compatible Markdown report(s) directly to `%USERPROFILE%\Downloads\` using practical **Title Case** (preserving exact upstream casing for forks like `DeepTutor`): `<Repo Title Case> - <Short Audit Identifier>.md` (e.g., `Music Manager - Code Audit.md`, `Music Manager - Security Audit.md`).
   * Include a **Metadata Header** (Repository, Branch, Commit SHA), **Coverage Ledger**, and **Unified `Phase 1–4` Execution Plan** (matching `UIUX.md` so combined runs merge cleanly).
   * Use this exact structure for every finding:
     * **ID & Module:** e.g., `[M1-01]`
     * **Status:** `confirmed` | `needs_validation`
     * **Severity / Impact:** `Critical` | `High` | `Medium` | `Low` | `Informational` (or `N/A — needs_validation`)
     * **Exact File Paths & Symbols:** `path/to/file.ext :: symbolName` (symbol anchors only; never use line numbers)
     * **Root Cause / Rationale:** Concise technical explanation grounded in the actual code.
     * **Concrete Actionable Fix or Patch Spec:** Exact patch specification, refactored contract, or replacement library/architecture.
7. **Post-Audit Closure Loop (Feed Outcomes Into Living Docs & Tests):** Whenever fixes from an audit report are implemented, persist durable outcomes before deleting the `Downloads\` report:
   * Non-obvious bug, concurrency, or security root causes -> add an automated regression test (`Verified By:` in `docs/PRODUCT.md`) + record a trap entry in `docs/DECISIONS_AND_TRAPS.md` (with a 1-line warning in root `AGENTS.md`).
   * Architectural trade-offs, rejected OSS swaps, or intentional waivers -> record a concise decision/waiver entry in `docs/DECISIONS_AND_TRAPS.md` so future audits never re-propose them.
   * Deferred companion/lateral features -> park in `docs/PRODUCT.md` Wishlist.

## Module 1: Bugs, Edge Cases, Concurrency & State Overlaps

*(Pair with the `systematic-debugging` skill when tracing active runtime failures.)*

* **Logic & Boundary Bugs:** Swallowed exceptions, broken retry/fallback paths, Windows path/Unicode/encoding quirks, cold-start vs. warm-start drift, and offline/permission failure states.
* **Concurrency & Races:** Out-of-order async resolution (stale responses overwriting newer state; missing `AbortController`/sequence IDs), concurrent file/DB writes, TOCTOU races, and re-entrant/double-trigger handlers.
* **State & Logic Overlaps:** Duplicate sources of truth drifting out of sync, competing DOM/state mutators, and overlapping shortcuts/command IDs.

## Module 2: Security, Isolation, Encryption & Attack Surfaces

*(Pair with the `security-audit` skill when available for deep vulnerability sweeps.)*

### 2.1 Audit Workflow (Cloudflare 6-Phase Adaptation)
1. **Reconnaissance:** Map trust boundaries, privilege levels, entry points, and sensitive data stores.
2. **Coverage-Led Hunting:** Sweep every entry point (IPC, HTTP, CLI args, parsers, DOM sinks, plugin hooks).
3. **Adversarial Validation:** Prove both attacker-controlled source and reachable sink/impact; reject theoretical issues blocked by framework escaping, CSP, or OS controls.
4. **Severity Calibration:** `Critical` (unauth RCE/account takeover/full data compromise) | `High` (auth/sandbox bypass, stored XSS, auth RCE) | `Medium` (constrained boundary violation) | `Low` (minor non-secret disclosure) | `Informational` (hardening gap).

### 2.2 High-Signal Attack Surfaces
* **Secrets & Crypto:** Hardcoded keys, plaintext tokens in logs/localStorage/tracked files, weak/deprecated primitives, or disabled TLS/JWT validation.
* **Isolation & Execution:** Electron `nodeIntegration: true` / `contextIsolation: false`, unscoped `iframe`s, shell/command injection (`shell: true`, `eval`), path traversal / zip slip, SSRF, and unsafe deserialization (`pickle`, `yaml.load`).
* **Client-Side & Messaging:** Reachable DOM XSS, `postMessage` missing exact origin/`event.source` checks, WebSocket `Origin`/token gaps, and credentialed CORS reflection.

## Module 3: Performance, Memory Leaks & Resource Lifecycle

*(Post-build read-only check. For proactive build-time perf architecture, runtime profiling commands, domain playbooks [SQLite/VFS/media/UI hot paths], or active measure -> edit -> benchmark loops, load `skills/app-optimize/SKILL.md` and enforce its 7-item Pre-Commit Performance Gate.)*

* **Diagnostic Priority (USE / RAIL / Zero-Work):** Check Errors -> Saturation (queues/swapping) -> Utilization across CPU, RAM, Disk I/O, and Network; verify input/frame budgets (`<50 ms` / `<16 ms`), `~0%` idle CPU (OS event hooks, zero polling), and `<1 s` cold shell load.
* **Lifecycle Cleanup:** Unremoved listeners/observers/timers, unbounded in-memory/disk caches, and unclosed file handles, streams, DB cursors, or child processes on unload/reload.
* **Hot-Path Bottlenecks:** Unvirtualized large lists (`>100` items), main-thread blocking I/O or parsing, redundant disk reads/writes, `OFFSET` pagination / N+1 queries (verify with `EXPLAIN QUERY PLAN`), full-file buffering, and heavy eager imports that should be lazy-loaded.

## Module 4: Data Integrity, Migrations & Backup Safety

Ensure user data, settings, and databases survive crashes, upgrades, and format transitions without silent corruption or loss.

* **Atomic Writes & Crash Safety:** Flag direct in-place overwrites of JSON, YAML, Markdown, or config files without write-to-temp-then-rename semantics (UTF-8 without BOM), file locking, or SQLite WAL/transaction boundaries.
* **Schema Versioning & Migrations:** Check whether stored data/configs carry an explicit schema version, handle missing/renamed/deprecated fields gracefully, and run idempotent forward migrations (with safe fallback on downgrade or malformed files).
* **Backup, Rollback & Recovery:** Verify whether destructive operations or upgrades create rolling backups, detect corrupted/truncated files cleanly, and offer recovery instead of silently resetting user data to defaults.
* **Import/Export Round-Trip Fidelity:** Audit whether exporting and re-importing data preserves all metadata, IDs, relationships, timestamps, and Unicode/escaping without drift.

## Module 5: Privacy, Offline-First & Network Hygiene

Verify that the app respects user privacy, avoids hidden external calls, and remains usable offline.

* **Hidden Outbound Requests & Telemetry:** Inventory every network call (`fetch`, `XMLHttpRequest`, WebSocket, update checks, analytics, third-party fonts/CDNs/icons). Flag any undisclosed or unnecessary external request.
* **Sensitive Data Leakage:** Check that local file paths, vault/document contents, clipboard history, API keys, and personal identifiers never leak into crash logs, debug dumps, browser referrers, URL query params, or unredacted LLM/API prompts.
* **Offline-First Resilience:** Identify hard runtime dependencies on remote CDNs, online fonts, or remote APIs that break core workflows offline; prefer `%LOCALAPPDATA%\SharedLibraries` or embedded offline assets.
* **Network Hygiene:** Check for missing request timeouts, unbounded retries, missing rate-limit handling, and improper `0.0.0.0` vs. `127.0.0.1` loopback binding exposing local services on the LAN.

## Module 6: Doc/Test Parity, Dead Code & Cross-References

Verify that what is documented, configured, and wired works end-to-end. *(For full UI surface inventory parity in `README.md`, pair with `UIUX.md` Module U10.)*

* **Living Doc & Anchor Parity:** Verify `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DECISIONS_AND_TRAPS.md`, and root `AGENTS.md` against actual code—checking live `path/to/file.ext :: symbolName` anchors and `Verified By:` test pointers.
* **Stale Code, Dead Functions & Feature Husks:** Flag unused exports, unreachable branches, orphaned CSS rules, abandoned migrations, leftover debug code, and half-built TODO husks that need completion or deletion.
* **Wiring & Ghost Settings:** Verify every setting, toggle, CLI flag, menu item, and hotkey is consumed by live logic (no "ghost settings" saved to config but never read) with zero broken route/command IDs.

## Module 7: Testability, Logging & Diagnostics

Assess how reliably bugs are caught in CI and diagnosed in the wild.

* **Critical-Path Test Coverage:** Identify high-risk business logic, parsers, state transitions, migrations, and security boundaries lacking unit/integration/E2E tests (or missing `Verified By:` links in `docs/PRODUCT.md`). Flag brittle or over-mocked tests that pass while real behavior is broken.
* **Structured Logging & Error Context:** Flag silent catches, vague `"Something went wrong"` errors, or noisy `console.log` spam. Recommend leveled logging with operation context and sanitized inputs.
* **Diagnostics & Reproducibility:** Check for health/status CLI checks (`--json`) or a "Copy Diagnostic Info" action (version, OS, redacted config, recent error tail).

## Module 8: Simplification, Intent-vs-Execution Challenge & Pruning

Aggressively reduce complexity without losing real capability.

* **Intent-vs-Execution Challenge (First-Principles Simplification):** Do not only tidy convoluted code in place—step back, compare each feature's live implementation (`docs/ARCHITECTURE.md`) against its pure user intention (`docs/PRODUCT.md`), and ask whether a fundamentally simpler, cleaner, and more robust execution method achieves the exact same outcome with fewer moving parts. Log any replaced execution method as a decision pivot in `docs/DECISIONS_AND_TRAPS.md`.
* **Logic & Function Simplification:** Flatten deeply nested conditionals, god functions, convoluted state machines, and boilerplate with guard clauses, lookup tables, or pure helpers.
* **Deduplication & Merging:** Merge copy-pasted utilities, duplicate storage/API wrappers, overlapping components, and redundant config schemas into one canonical module.
* **Modularization & Pruning:** Split monolithic files mixing UI, business logic, and I/O into single-responsibility modules; prune over-engineered indirection and low-value feature bloat.

## Module 9: Architectural Decisions & Structural Robustness

Evaluate macro-level design choices limiting reliability, extensibility, or maintainability.

* **Key Architectural Bottlenecks:** Flag storage format limits, tight host coupling, blocking pipelines, or fragile client-server boundaries, proposing concrete upgrades with trade-offs.
* **Hole-in-the-Bucket Triage:** Flag load-bearing structural leaks (broken core invariants, cascading instability, or leaky foundations) that invalidate higher-level features or optimizations so they are fixed in Phase 1 before Phase 3/4 additions.
* **Fault Isolation & Resilience:** Verify error boundaries and graceful degradation when optional services (e.g., local proxies, plugins, network) are offline.
* **Standalone / Shared Readiness:** When auditing a plugin or script outgrowing its host, specify the core decoupling and CLI/API/shared-library extraction path.

## Module 10: Automation & Agent Readiness (CLI, API, URI & MCP)

Ensure core capabilities can be driven by scripts and AI agents without GUI clicks.

* **Headless Core Decoupling:** Extract core logic trapped inside DOM events or modals into pure, UI-agnostic service functions.
* **Scriptable Entry Points:** Audit or spec CLI flags with deterministic exit codes, `--json` output, URI schemes, loopback HTTP/IPC endpoints, or MCP tools (syncing ports/CLIs in `ecosystem-registry.json`).
* **Idempotency & Guardrails:** Support `--dry-run`/preview modes, strict input validation, idempotent re-runs, and confirmation flags for destructive actions.

## Module 11: External Leverage, OSS/Software Reuse & Dedicated App Ecosystem

Prevent reinventing the wheel by checking external open-source, source-available, personal-use-allowed, or proprietary software and local shared assets first.

* **Battle-Tested Libraries & Shared Assets:** Recommend maintained, license/terms-compatible libraries or tools (and check `%LOCALAPPDATA%\SharedLibraries` / `THIRD_PARTY_NOTICES.md` impact) to replace fragile hand-rolled parsers, editors, virtual lists, or crypto.
* **Feature Harvesting & Composable / Hybrid Reuse (Not All-or-Nothing):** Identify comparable plugins, forks, or apps whose proven modules, patterns, algorithms, or workflows can be adapted or forked. Never force a binary all-or-nothing choice between Fork A, Fork B, or custom code—when candidates each excel at different parts, evaluate **cherry-picking and combining compatible parts** across multiple options alongside custom-written code wherever bespoke logic is cleaner or better suited (verifying license and architectural compatibility).
* **Build vs. Adopt vs. Bridge vs. Hybrid:** Candidly recommend whether to **Replace** a weak custom module with a dedicated app/library, **Bridge** to it via CLI/URI/API/MCP, **Merge** overlapping local tools, or **Compose** a hybrid of cherry-picked external parts + targeted custom code.

## Module 12: Lateral Features, QoL Upgrades & Ecosystem Ripple

Make existing features feel complete and cohesive. *(For cross-platform UI patterns like Unified Action Registry and Density Toggle, see `UIUX.md` Part 3.)*

* **Companion Features & QoL:** Identify missing natural counterparts (export without import, create without duplicate/template, filter without reset/presets, bulk select without bulk actions).
* **Ecosystem Ripple Check:** Audit the full supporting lifecycle of every present domain capability:
  * **Settings / Config:** Instant apply/preview, guarded reset-to-defaults, portable import/export, and Show/Hide toggles for advanced options.
  * **Data Views / Editors:** Search/sort/filter, empty/loading/error triad, virtualization for large sets, undo/redo, dirty-state protection, and crash recovery.
  * **External Sync / Integrations:** Connection health indicator, offline queue/retry with backoff, rate-limit handling, and manual refresh trigger.

## Module 13: Docs & Codebase ROI Audit (Value vs. Maintenance & Context Cost)

Candidly evaluate whether parts of the codebase, docs, CI checks, or rules actually earn their keep—weighing real user/agent value against maintenance overhead, complexity, CI friction, and context/token cost.

* **Docs, Rules & Process ROI:** Flag bloated or duplicated docs, rigid custom Markdown/tag DSLs, boilerplate diagrams/templates, or validators that police formatting instead of catching real bugs. Check whether always-loaded rules (like `AGENTS.md`) can be trimmed or moved into on-demand skills/scripts, specifically testing:
  * **Default-Behavior Check ("Restating the Obvious"):** Separate non-obvious personal/environment invariants (keep) from generic baseline knowledge frontier models already follow (trim, keeping a 1-liner only if weaker/non-frontier models need it).
  * **Absolute vs. Threshold Friction:** Flag `ALWAYS`/`NEVER` tool or workflow mandates that stall simple tasks or waste tool calls where a threshold trigger (*when unfamiliar / shared / irreversible*) preserves capability with less friction.
  * **Live Wiring & Scope Verification:** Verify rules and skills actually load in target harnesses (symlinks/junctions/`skills.json`) and that repo-local blocks do not leak into global rules.
* **Codebase Abstraction & Dependency ROI:** Flag premature abstractions, pass-through wrapper layers, over-engineered plugin/config machinery, fragile custom reimplementations, or heavy dependencies whose complexity, build time, or breakage rate outweighs their payoff.
* **Feature & Surface ROI:** Flag rarely used features, flags, or scripts that complicate core flows, slow down every refactor, or require disproportionate upkeep for minimal user benefit.
* **ROI Verdict Table:** Summarize every audited item in a concrete table (`Item | Value Delivered | Ongoing Cost (Maintenance / Friction / Context) | Verdict | Action`) using one of four verdicts: **Keep** (high ROI), **Simplify** (keep intent, cut ceremony/indirection), **Move On-Demand** (extract to optional skill/script/doc), or **Drop** (negative ROI — delete).

## Module 14: Agent Handoff Packaging, Unified Phases & Closure Loop

*(Closing module—run after selected modules or combined `AUDITS.md` + `UIUX.md` audits to produce one execution-ready roadmap.)*

* **Deduplicate & Cross-Link Findings:** Merge overlapping findings across `AUDITS.md` (`[M*-*]`) and `UIUX.md` (`[U*.*]`) into single canonical fix items.
* **Unified `Phase 1–4` Execution Plan** (shared identically with `UIUX.md`):
  * **Phase 1 — Stability, Security, Data Safety & Entry-Point Guardrails:** Critical/High bugs, races, security/isolation flaws, atomic writes, memory leaks, primary launch parity, and destructive-action guardrails.
  * **Phase 2 — Parity, Token Hygiene, Cleanup & Core Architecture:** Dead code pruning, deduplication, semantic design tokens (zero raw color leaks), broken cross-references, core regression tests, and structural refactors.
  * **Phase 3 — UI/UX Polish, Surfaces, Motion & Accessibility:** Overflow/z-index discipline, Light/Dark contrast parity, workspace/contextual surfaces, Show/Hide progressive disclosure, reduced-motion, and full keyboard/ARIA operability.
  * **Phase 4 — Automation, OSS Leverage, Living Docs & Lateral Ecosystem:** CLI/API/MCP hooks, library swaps, `docs/` + `Verified By:` sync, trap/decision/wishlist closure routing, and cherry-picked companion features.
* **Verification Checklist:** Concrete CI/CLI commands, theme/keyboard/offline checks, and regression tests required to close each phase.
