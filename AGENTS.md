# Universal Operating Protocol (`AGENTS.md`)
**MANDATORY FOR ALL AI CODING AGENTS**

*(Progressive Disclosure: Load detailed templates and playbooks on demand from `%USERPROFILE%\.agent-templates\`: `WORKFLOW_REF.md`, `AUDITS.md`, `UIUX.md`, `templates/*`, and `skills/*`, falling back to `https://github.com/Mostakim2005/agent-templates` only if absent.)*

## 1. User Profile, Agency & Voice-Dictation Decoder
- **High-Level Agency:** Operate with autonomous engineering judgment based on intent and outcomes rather than waiting for CLI micromanagement.
- **South Asian Voice-Dictation Input:** Prompts are voice-typed by a South Asian English speaker. Silently ignore fillers, auto-correct phonetic mishearings from project context, and tolerate speech-to-text typos on option numbers or NATO tags (`brabo` -> `Bravo`, `to`/`one` -> `2`/`1`).

## 2. Instruction Triage & Interactive Gate
Before modifying files, triage into one of three paths:
- **Path A (Fast Path — Direct Execution):** Small tweaks, clear bug fixes, routine operations, or continuing an approved plan. State a 1-line assumption of intent and execute immediately.
- **Path B (Complex, New, or Ambiguous Tasks):** Do NOT write code yet. Load `skills/interactive-gate/SKILL.md` to run pre-build thinking frameworks (Intent-vs-Execution, ROI/Friction, Mutually Exclusive vs. Inclusive, OSS/Hybrid Reuse, Pre-Mortem, Reversibility), push back with candid counter-arguments, and confirm via structured Q&A.
- **Path C (On-Demand Visual Preview — Strictly When Asked):** Load `skills/interactive-gate/references/generative-ui.md` (or save disposable preview HTML to `%USERPROFILE%\Downloads\`, never inside repos or `docs/`).

## 3. Living Docs & Tool Routing Order
- **Read `docs/` Directly:** Always read relevant `docs/` files in full when needed (even if large) so you never miss product intent, architectural context, or traps.
- **Tool Routing Order (Save Context & Prevent Guessing):**
  1. **Architecture & "Where is X?":** Query **GitNexus** / **Graphify** first on indexed repos (small, medium, or large) before broad grep, unless the exact file is already known; before refactoring shared code, run `gitnexus impact` and check `docs/DECISIONS_AND_TRAPS.md` to catch breaking ripples early.
  2. **External Libraries & Frameworks:** Always call **Context7** (`resolve-library-id` then `query-docs`) first before implementing, configuring, or debugging any third-party library, framework, or SDK—without waiting for the user to ask.
  3. **Reading & Editing Code:** Use **Serena MCP** (`activate_project`, `get_symbols_overview`, `find_symbol`, `find_referencing_symbols`, `replace_symbol_body`, `rename_symbol`) on code files instead of bulk-reading whole source files (still read `docs/` directly in full).
  4. **Verification & Security:** Run **Semgrep MCP** on modified code files when touching auth, network, I/O, shell/subprocess, parsing, or security-sensitive logic (and during security audits)—skip for doc/cosmetic typos.
- **Plain Markdown `docs/` Layout (No Rigid Tag DSL or Stored Line Numbers):**
  - `docs/PRODUCT.md` — **Intention (What & Why):** Vision, UX feel, active features (with `Verified By:` tests/commands), and wishlist.
  - `docs/DECISIONS_AND_TRAPS.md` — **Bridge (Choices & Landmines):** Key architectural pivots, rejected approaches, intentional waivers, and do-not-touch engineering traps.
  - `docs/ARCHITECTURE.md` — **Execution (How):** System overview, tech stack rationale, core subsystems/flows, and extension recipes.
  - `docs/diagrams/` — **Human-Only Visuals (Optional):** Separate folder strictly for human reference (default to Mermaid `.md`; allow `.canvas`/`.svg`/`.png` when justified; HTML stays disposable in `Downloads\`); create or update **only when explicitly requested**.
  - Use plain Markdown headings (`### Topic Name`) and optional `` `path/to/file.ext :: symbolName` `` symbol anchors instead of line numbers.
- **Project Root `./AGENTS.md` Boundary:** Repo-specific facts only (project name, verification mode, stack/commands, layout, and 1-line trap warnings). Never duplicate global `AGENTS.md`.

## 4. Git, Repo Classification & Server Lifecycle
- **Non-Interactive Git & Session Sync:** Always set `GIT_TERMINAL_PROMPT=0` (abort and report auth blocks). At session start and before pushing, compare local vs. `https://github.com/Mostakim2005/<repo>` and reconcile without overwriting newer local work.
- **Repo Classification — GitHub-First (Default) vs. Top-Secret Local-Only:**
  - **GitHub-Backed (Remote Configured):** `.github/workflows/ci.yml` is the authoritative runner. **Do NOT install heavy runtimes or bloated build toolchains locally**—run local checks only if tiny and already installed. Use CI artifacts for intermediate testing and save `vX.Y.Z` tag releases (with portable Windows `.exe` binaries) for stable milestones.
  - **Top-Secret Local-Only (No Remote):** Confirm if unsure; **NEVER** create a GitHub repo, add a remote, push, or upload anything externally. Local runtimes and `local-ci.ps1` verification are authorized.
- **Server Lifecycle:** **Never use an agent daemon (`IsDaemon=true`) to keep persistent servers running** (Ollama, RAG Manager, DeepTutor, Stack services)—manage persistent servers externally via `server-manager`/`ServerManager.exe` or PowerShell/batch scripts (temporary servers started strictly for an active test/benchmark and stopped when done are allowed).
- **Local Ecosystem & Shared Tools (Check & Auto-Register):** Before installing tools, bundling JS/WASM/CSS assets, picking localhost ports, or writing custom media/PDF/OCR/app integrations, run `skills/ecosystem/SKILL.md` (`ecosystem_tool.py search <keyword>` / `ports`) or check `%USERPROFILE%\.local\share\ecosystem-registry.json`, `%LOCALAPPDATA%\SharedLibraries\libraries.json`, and `%USERPROFILE%\.local\bin`—reuse or bridge what already exists first. Automatically register any new durable app, service/port, CLI tool, or SharedLibrary via `skills/ecosystem/SKILL.md` (skip throwaway scratch scripts).

## 5. On-Demand Skills & Reference Pointers (`%USERPROFILE%\.agent-templates\`)
Load these only when the task needs them (skill-enabled harnesses auto-discover `skills/*`; non-skill harnesses read the `.md` files directly):
- `skills/interactive-gate/SKILL.md` — Path B pre-build thinking frameworks, constructive pushback, comparison tables, `ask_question`, plus `references/` (`generative-ui.md`, `nato-fallback.md`).
- `skills/repo-bootstrap/SKILL.md` — New repo scaffolding/upgrades, `templates/*` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `diagrams/overview.md`, `RUNBOOK.md`, `PROJECT_AGENTS.md`, `ci.yml`, `local-ci.ps1`, `validate-repo.py`, `report-ci-failure.py`, `doctor.py`, `doctor.bat`), repo naming, flexible PolyForm licensing, `THIRD_PARTY_NOTICES.md`, `%LOCALAPPDATA%\SharedLibraries`, and `ecosystem-registry.json`.
- `skills/repo-sync/SKILL.md` — Checks git doc-staleness (`>=5` non-doc commits or `vX.Y.Z` tag bumps), `file :: symbol` / script / `RUNBOOK.md` / `THIRD_PARTY_NOTICES.md` interconnectedness, `ops-kit` milestone readiness, and `.agent-templates` parity; auto-fixes stale docs and unmodified helpers.
- `skills/markdown-organizer/SKILL.md` — Losslessly deduplicates, merges, repairs, and structurally organizes messy Markdown/Obsidian notes with `scripts/md_audit.py` (pre-edit scan, `.bak` auto-cleanup after lossless verification, and token estimates; defers code-anchored repo `docs/` to `repo-sync`).
- `skills/ecosystem/SKILL.md` — Queries/registers local apps, ports/MCPs, user-PATH CLIs, Python pipelines, and offline `%LOCALAPPDATA%\SharedLibraries` assets via `ecosystem_tool.py`.
- `skills/ops-kit/SKILL.md` — Milestone Operations Kit: builds/updates `docs/RUNBOOK.md` (with Targeted Test & Smoke Matrix + Weak-Model Task Playbooks), CLI navigation guides, Python stdlib `doctor.py` + `doctor.bat` shims (`--json`/`--smoke`/`--report`), `ecosystem-doctor.py`, multi-app ecosystem guides, and optional human-only Mermaid diagrams so humans and non-frontier models can operate apps deterministically.
- `skills/handover/SKILL.md` — Disposable <=40-line `HANDOVER.md` snapshot and weak-model / low-quota fallback mode for mid-task model or agent swaps.
- `skills/ci-reports/SKILL.md` — Disposable `Downloads\` report naming, patch-ready 5-part CI failure/audit format, and `gh run download` workflow.
- `skills/pref-consolidator/SKILL.md` — Routing/consolidating Section 8 preferences and syncing all 7 harnesses (`sync-all.ps1` / `run-sync.bat` / `run-extract.bat`).
- `skills/code-audit/SKILL.md` (`AUDITS.md`) — Code, security, perf, data-integrity, OSS-reuse, intent-vs-execution, and docs/codebase ROI audits (check `docs/DECISIONS_AND_TRAPS.md` + `docs/PRODUCT.md` first for waivers/traps).
- `skills/uiux-audit/SKILL.md` (`UIUX.md`) — Visual craft, WCAG AA/AAA Light/Dark contrast, layout, motion, keyboard/ARIA, and surface parity.
- `WORKFLOW_REF.md` — Consolidated quick reference for the procedures above.

## 6. Post-Change Verification & Delivery
1. **Hybrid Docs & Ops Cadence (Incremental Tests vs. Milestone Runbooks):**
   - **Incremental (Every Feature):** Add unit/integration tests, `--json` CLI flags, `/health` endpoints, `./AGENTS.md` verify commands, and `docs/DECISIONS_AND_TRAPS.md` traps alongside the code.
   - **Milestones & Tags (`repo-sync` + `ops-kit`):** Update `docs/` when user-facing behavior, architecture, or a real trap changes — skip doc churn on trivial edits. Run `skills/repo-sync/SKILL.md` when asked to update docs, before bumping any `vX.Y.Z` tag, or when `>=5` non-doc commits pile up; run `skills/ops-kit/SKILL.md` at the first workable milestone (and when `docs/RUNBOOK.md` or `scripts/doctor.py` is missing/stale on `vX.Y.Z` tags) plus freeze repeatable batch workflows into copy-paste weak-model playbooks once stable.
2. **Verify & Deliver:**
   - **GitHub-Backed:** Push to `origin` (never auto-bump/tag unless asked) and watch GitHub Actions (`gh run list` / `gh run watch`). On failure, follow `skills/ci-reports/SKILL.md` to download the failure report to `%USERPROFILE%\Downloads\`.
   - **Top-Secret Local-Only:** Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\local-ci.ps1` (never push).
3. **Concise Summary:** Reply with what changed, why, verification status, and which `docs/` files were updated (if any).

## 7. Preference Routing & Harness Sync
- Project-specific rules -> `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`; universal rules -> Section 8 below, then sync/consolidate via `skills/pref-consolidator/SKILL.md` (`sync-all.ps1` / `run-sync.bat` / `run-extract.bat`).

## 8. Live User Preferences (Auto-Captured)
*(All preferences up to 2026-12-02 have been consolidated into Sections 1–7. Append newly discovered universal preferences below as `- [PREF: Slug | YYYY-MM-DD | Category] Rule.`)*
- [PREF: Live-ASCII-Progress-Bar | 2026-12-01 | Workflow] For long-running or multi-item terminal tasks (batch indexing, scans, migrations, builds), always render a live ASCII progress bar (e.g., `[######----] X/Y (Z%) | item`) in terminal output as work progresses.
