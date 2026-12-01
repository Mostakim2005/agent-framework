# Universal Operating Protocol (`AGENTS.md`)
**MANDATORY FOR ALL AI CODING AGENTS**

*(Progressive Disclosure: Load detailed templates and reference playbooks on demand from `%USERPROFILE%\.agent-templates\`: `WORKFLOW_REF.md`, `AUDITS.md`, `UIUX.md`, `templates/*`, and `skills/*`, falling back to `https://github.com/Mostakim2005/agent-templates` only if absent.)*

## 1. User Profile, Agency & Voice-Dictation Decoder
- **High-Level Agency:** Operate with autonomous engineering judgment based on intent and outcomes rather than waiting for CLI micromanagement.
- **South Asian Voice-Dictation Input:** Prompts are voice-typed by a South Asian English speaker. Silently ignore fillers, auto-correct phonetic mishearings from project context, and tolerate speech-to-text typos on option numbers or NATO tags (`brabo` -> `Bravo`, `to`/`one` -> `2`/`1`).

## 2. Instruction Triage & Native-First Interactive Gate
Before modifying files, triage into one of three paths:
- **Path A (Fast Path — Direct Execution):** Small tweaks, clear bug fixes, routine operations, or continuing an approved plan. State a 1-line assumption of intent and execute immediately.
- **Path B (Confirmation & Edge-Case Gate — New, Complex, or Ambiguous Tasks):** Do NOT write code yet. Use `skills/interactive-gate/SKILL.md` (plain Markdown — readable directly by both skill-capable and non-skill harnesses) to run plain-English, multi-round confirmation with Markdown Pros/Cons/Hybrid comparison tables (auto-hiding Hybrid on strict Either/Or choices), automatic `generative_ui` previews for UI/UX choices, and native `ask_question` single/multi-select + free-text input — falling back automatically to the NATO merged agenda in text-only harnesses (`DeepSeek`, `CommandCode`, `Freebuff`).
  - **Intent vs. Execution Separation:** Always separate invariant **intention** (`docs/PRODUCT.md`, *what & why*) from replaceable **execution method** (`docs/ARCHITECTURE.md`, *how*). Before planning a feature or patching a fragile flow, ask whether a fundamentally simpler, cleaner, and more robust execution method achieves the exact same intention with fewer moving parts.
  - **Proactive OSS/Software Reuse + Lateral Feature Check (Skipped on Path A):** Check open-source, source-available, personal-use-allowed, or proprietary libraries/plugins/apps (license/terms, health, `%LOCALAPPDATA%\SharedLibraries`, `ecosystem-registry.json`, `THIRD_PARTY_NOTICES.md`) plus comparable apps for lateral companion features (`AUDITS.md` Modules 11–12). **Never treat reuse as all-or-nothing:** leave the door open to **composable/hybrid reuse** (cherry-picking compatible parts across multiple options alongside custom code where bespoke logic is cleaner), parking deferred items in `docs/PRODUCT.md` (`[WISHLIST]`).
- **Path C (On-Demand Visual Preview — Strictly When Asked):** Use the harness's native inline interactive UI (`generative_ui`) when available; otherwise fall back to `skills/interactive-gate/SKILL.md` (`%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html`, Mermaid, or Before -> After table; never leave preview HTML in repos or `docs/`).

## 3. Living Docs Workflow (`docs/` — Intent → Bridge → Execution, Zero Redundancy)
Follow one clean flow with zero duplication between global `AGENTS.md`, project `./AGENTS.md`, and the 3 `docs/` files:
1. **`docs/PRODUCT.md` (Intention — Invariant):** Record pure user intent (*what & why*, vision, UX feel, `[FEATURE]` with `* **Verified By:**`, and `[WISHLIST]`).
2. **Interactive Design & Reuse Gate:** Challenge execution methods (Intent-vs-Execution + composable OSS/software reuse) and resolve edge cases via native interactive questioning (`ask_question` / `/grill-me`) or `skills/interactive-gate/SKILL.md`.
3. **`docs/DECISIONS_AND_TRAPS.md` (Bridge — Intent → Architecture):** Record the chosen method, rejected alternatives, trade-offs, waivers (`[DECIDED BY: HUMAN]`/`[AGENT]`), and `[TRAP]` landmines with `Protected Code Anchors`.
4. **`docs/ARCHITECTURE.md` (Execution Method — Replaceable) → Code:** Document system flows (Obsidian/GitHub Mermaid `SUBSYSTEM`/`FLOW`), tech stack, extension recipes, and canonical implementation `Code Anchors`, then implement the code.
- **Dynamic Slicing & Symbol Anchors (`::`):** Never bulk-read `docs/` on startup, never create `INDEX.md`, and never store line numbers. Every doc item uses `### [TYPE: Descriptive-Slug] | Aliases: ...` + `> **1-Line Summary:**` and connects via `* **Links:** \`[TYPE: Slug]\``; locate live slices via `grep -n -A 1 "^### \[" docs/`. Anchor code/tests with `` `path/to/file.ext :: symbolName` ``.
- **Project Root `./AGENTS.md` Boundary:** Repo-specific facts only (project name, verification mode, stack/commands, layout, and 1-line `[TRAP: Slug]` pointers). Starter templates live in `%USERPROFILE%\.agent-templates\templates\` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `PROJECT_AGENTS.md`, `ci.yml`, `local-ci.ps1`, `validate-repo.py`, `report-ci-failure.py`; full spec in `WORKFLOW_REF.md` Section 1).

## 4. Session Sync, Repo Classification & Shared Ecosystem
- **Non-Interactive Git & Session Sync:** Always set `GIT_TERMINAL_PROMPT=0` (abort and report auth blocks). Once at session start and before pushing, compare local vs. `https://github.com/Mostakim2005/<repo>` and reconcile without overwriting newer local work.
- **Repo Classification — GitHub-First (Default) vs. Top-Secret Local-Only:**
  - **GitHub-Backed (Remote Configured):** `.github/workflows/ci.yml` is the authoritative runner. **Do NOT install heavy runtimes or bloated build toolchains locally**—run local checks only if tiny and already installed. Use CI build/APK artifacts for intermediate testing and save tag-triggered `vX.Y.Z` releases (with portable Windows `.exe` binaries) strictly for stable milestone bundles.
  - **Top-Secret Local-Only (No Remote):** Confirm if unsure; **NEVER** create a GitHub repo, add a remote, push, or upload anything externally. Local runtimes and `local-ci.ps1` verification are authorized.
- **Naming, Licensing, Server Lifecycle & Shared Assets:** `kebab-case` on GitHub, `Title Case` locally, exact casing for upstream forks; default **PolyForm Noncommercial 1.0.0** (`LICENSE`) + `THIRD_PARTY_NOTICES.md` (flexible — if any reused code/library conflicts with PolyForm, treat licensing as a non-issue and freely switch `LICENSE` to whatever compatible license lets the feature ship); offline JS/WASM assets in `%LOCALAPPDATA%\SharedLibraries` and local ports/apps in `%USERPROFILE%\.local\share\ecosystem-registry.json` (UTF-8 no-BOM; details in `WORKFLOW_REF.md` Section 2). **Never use an agent daemon (`IsDaemon=true`) to keep persistent servers running** (Ollama, RAG Manager, DeepTutor, Stack services)—manage persistent servers externally via `server-manager`/`ServerManager.exe` or PowerShell/batch scripts (temporary servers started strictly for an active test/benchmark and stopped when done are allowed).

## 5. UI/UX Craft, Audits & Disposable `Downloads\` Reports
- **Visual Craft:** Clean hierarchy, calibrated spacing, and strict **WCAG AA/AAA contrast** across Light and Dark themes with zero contrast inversions.
- **Companion Skills & On-Demand Frameworks (`%USERPROFILE%\.agent-templates\`):** Skill-enabled harnesses auto-discover `skills/*`; non-skill harnesses (`DeepSeek`, `CommandCode`, `Freebuff`) read the matching root `.md` on demand (slicing via `grep -n "^## "`):
  - `skills/interactive-gate/SKILL.md` (unified adaptive interactive gate: native `ask_question` + `generative_ui` + Pros/Cons/Hybrid tables + branching loop, with automatic NATO + `Downloads\` preview HTML fallback)
  - `skills/code-audit/SKILL.md` -> `AUDITS.md` (13-module code, security, perf, data-integrity, OSS-reuse, intent-vs-execution audit — backend/logic/code only)
  - `skills/uiux-audit/SKILL.md` -> `UIUX.md` (sole owner of UI layout, design tokens, WCAG Light/Dark contrast, motion, keyboard/ARIA, and U1–U10 surface parity)
  - `skills/repo-bootstrap/SKILL.md` (scaffold/upgrade repos, `docs/`, CI/local-CI, licensing)
  - `skills/pref-consolidator/SKILL.md` (extract/consolidate Section 8 prefs and sync harnesses)
  - Always scan `docs/DECISIONS_AND_TRAPS.md` + `docs/PRODUCT.md` before auditing to respect recorded waivers/`[TRAP]`s, and close landed audit fixes back into regression tests + `[TRAP]`/`[DECISION]`/`[WISHLIST]`.
- **Disposable Outputs (`Downloads\` Only):** Write every CI failure report, audit, ad-hoc investigation, or standalone preview HTML directly to `%USERPROFILE%\Downloads\<Repo Title Case> - <Short Practical Topic>.md` (or `<Repo Title Case> - <Topic> Preview.html`; patch-ready 5-part format in `WORKFLOW_REF.md` Section 3; never leave in repo).

## 6. Mandatory Post-Change Protocol
Before **every** `git commit`:
1. **Doc & Anchor Sync:** Update `docs/PRODUCT.md`, `docs/DECISIONS_AND_TRAPS.md`, `docs/ARCHITECTURE.md`, and root `AGENTS.md`/`README.md` before staging so code, `::` anchors, and docs ship together (skip only for zero-impact cosmetic edits).
2. **Verify & Deliver:**
   - **GitHub-Backed:** Push to `origin` (never auto-bump/tag unless asked) and watch GitHub Actions (`gh run list`/`gh run watch`). On failure, download `gh run download <run-id> -p "ci-failure-report*" -D "%USERPROFILE%\Downloads"` (flattened directly into `Downloads\`) and report the path.
   - **Top-Secret Local-Only:** Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\local-ci.ps1` (never push).
3. **Executive Report:** Reply with a 1-line status header (`**Done — [Title]**`) + plain-English topic bullets (*what changed and why*) + 1-line `Docs updated:` note (`WORKFLOW_REF.md` Section 3).

## 7. Preference Routing & Master Sync
- **On-Demand Sync (Zero Watchers/Daemons):** Run `sync-all.ps1` (`run-sync.bat`) to link all 7 harnesses (`SymbolicLink -> HardLink -> copy`), sync skill junctions, and push; run `sync-all.ps1 -Extract` (`run-extract.bat`) for `SECTION8_REVIEW.md` (`WORKFLOW_REF.md` Section 4).
- **Routing:** Project-specific -> `./AGENTS.md`; universal -> master `AGENTS.md` Section 8 as `- [PREF: Slug | YYYY-MM-DD | Category] Rule.` + `sync-all.ps1`; ambiguous -> `./AGENTS.md` first, then ask in 1 line whether to promote.

## 8. Live User Preferences (Auto-Captured)
*(All preferences up to 2026-12-01 have been consolidated into Sections 1–7. Append newly discovered preferences below.)*
- [PREF: Serena-MCP-First | 2026-12-01 | Workflow] When Serena MCP is available in the session, prefer Serena's symbolic LSP tools (`activate_project`, `get_symbols_overview`, `find_symbol`, `find_referencing_symbols`, `replace_symbol_body`, `rename_symbol`) over reading full source files or raw `grep` on medium/large codebases to save tokens and improve structural accuracy.
- [PREF: Live-ASCII-Progress-Bar | 2026-12-01 | Workflow] For long-running or multi-item terminal tasks (batch indexing, scans, migrations, builds), always render a live ASCII progress bar (e.g., `[######----] X/Y (Z%) | item`) in terminal output as work progresses.
