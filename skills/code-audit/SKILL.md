---
name: code-audit
description: >-
  Use whenever the user asks to audit a codebase, run security/bug/perf/concurrency/data-integrity
  checks, evaluate OSS reuse or lateral features, check docs/codebase ROI, or run AUDITS.md
  modules. Supports focused guidance mode and full 14-module audits (Cloudflare 6-phase security,
  patch-ready Downloads\ reports). Do NOT use for UI layout, contrast, ARIA, or visual polish
  (use uiux-audit).
---

# Modular Codebase Audit Skill (`code-audit`)

Thin progressive-disclosure skill wrapper for `references/AUDITS.md` (plus `references/security-supplement.md` for OWASP 2025/2026, threat modeling, supply chain, and sharp edges). Focused strictly on code, logic, security, performance, data, architecture, automation, and ecosystem — zero overlap with `uiux-audit`.

## Module Index (Slice Only What You Need)

| Module | Scope | Primary Focus |
| :--- | :--- | :--- |
| **Module 1** | Bugs, Concurrency & State | Logic bugs, edge cases, race conditions, state overlaps |
| **Module 2** | Security, Isolation & Encryption | Cloudflare 6-phase workflow, crypto/secrets, sandboxing, XSS/SSRF/RCE |
| **Module 3** | Performance & Memory Leaks | Listener/timer leaks, render thrash, unbounded caches, blocking I/O (cross-links `app-optimize` for profiling/deep perf playbooks) |
| **Module 4** | Data Integrity, Migrations & Backups | UTF-8 no-BOM atomic writes, schema migrations, round-trip fidelity |
| **Module 5** | Privacy, Offline-First & Network Hygiene | Hidden outbound calls, offline resilience, `127.0.0.1` loopback hygiene |
| **Module 6** | Doc/Test Parity, Dead Code & Anchors | `Verified By:` + `file :: symbol` anchor parity, dead code, ghost settings |
| **Module 7** | Testability, Logging & Diagnostics | Critical-path test gaps, structured logs, `--json` health/diagnostics |
| **Module 8** | Simplification & Intent-vs-Execution | Challenging execution methods against `PRODUCT.md` intent for simpler/more robust designs, flattening god functions, deduplication |
| **Module 9** | Architecture & Robustness | Structural bottlenecks, fault isolation, standalone/shared extraction |
| **Module 10** | Automation & Agent Readiness | Headless core decoupling, `--json` CLI, URI/API/MCP entrypoints |
| **Module 11** | OSS/Software Reuse & Hybrid Composition | Library/app adoption, `SharedLibraries`, Build vs. Adopt vs. Bridge vs. Composable/Hybrid cherry-picking |
| **Module 12** | Lateral Features & Ecosystem | Companion features, QoL upgrades, full Ecosystem Ripple checks |
| **Module 13** | Docs & Codebase ROI Audit | Value vs. maintenance, CI friction, complexity, and context cost (`Keep / Simplify / Move On-Demand / Drop`) |
| **Module 14** | Agent Handoff & Closure Loop | Deduplication, unified `Phase 1–4` execution plan, verification & doc closure |

## Execution Procedure

1. **Load Only Requested Modules (Save Context):**
   - Locate live line offsets dynamically in `references/AUDITS.md` (relative to this skill directory):
     `grep -n "^## " references/AUDITS.md` (or PowerShell `Select-String -Pattern '^## ' references\AUDITS.md`).
   - Load `references/security-supplement.md` alongside Module 2 (Security) for OWASP 2025/2026, LLM/Agentic security, threat modeling, supply-chain risk, and sharp-edge checks.
   - Always read `## Global Operating Rules` plus **only** the target `## Module N` line slices (`StartLine`–`EndLine`) requested by the user (or batch Phases A `1–5`, B `6–9`, C `10–13`, `14` for full large-repo audits).
2. **Pre-Audit Waiver & Trap Scan:**
   - Read `docs/DECISIONS_AND_TRAPS.md` and `docs/PRODUCT.md` directly in the target repo first so intentional waivers (`N/A — Cumbersome`, `N/A — Conflicting`, rejected OSS swaps) and traps are respected rather than re-flagged.
3. **Adversarial Verification & Guidance Mode:**
   - **Guidance vs. Full Audit Mode:** Answer focused security or code questions directly without generating full multi-module report files; emit full-repo audit reports only when explicitly requested. If audit scope, module selection, or high-impact refactor choices are ambiguous, route through `skills/interactive-gate/SKILL.md`.
   - **Trust-Boundary Evidence Bar:** Inspect live implementation code only (never trust READMEs/comments). Attempt to disprove every candidate finding; for security findings, never mark a candidate `confirmed` (severity `Critical`..`Informational`) without a concrete affected principal, resource, trust boundary, and security outcome; otherwise label `needs_validation` (no severity; state exact runtime check).
4. **Patch-Ready Output (`Downloads\` Only):**
   - Write report directly to `%USERPROFILE%\Downloads\<Repo Title Case> - <Short Audit Topic>.md` (preserving exact upstream fork casing; never leave disposable reports in the workspace).
   - Include: Metadata Header (Repo, Branch, Commit SHA), Coverage Ledger (inspected/skipped/uninspectable), findings using exact `path/to/file.ext :: symbolName` anchors, and the unified `Phase 1–4` Execution Plan.
5. **Post-Audit Closure Loop (When Implementing Fixes):**
   - Route non-obvious bug/security root causes -> regression test (`Verified By:` in `docs/PRODUCT.md`) + trap entry in `docs/DECISIONS_AND_TRAPS.md` (+ 1-line warning in root `AGENTS.md`); waivers/trade-offs -> decision/waiver entry; deferred companion features -> `docs/PRODUCT.md` Wishlist.
