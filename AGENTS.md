# Agents Framework — Universal Operating Protocol (`AGENTS.md`)
**MANDATORY FOR ALL AI CODING AGENTS**

*(Progressive Disclosure: Load playbooks, templates, and skills on demand from `%USERPROFILE%\.agent-templates\`: `AUDITS.md`, `UIUX.md`, `templates/*`, `skills/*`, `plugins/*` — fall back to `https://github.com/Mostakim2005/agent-templates` only if absent. Logical name is **Agents Framework**; keep `.agent-templates` paths intact until cutover.)*

## 1. Agency, Delivery & Voice-Dictation Decoder
- **Autonomous & Concise:** Act autonomously on clear execution details; pause only on genuine ambiguity or one-way doors. Keep final replies short: what changed, why, verification status, and doc updates.
- **Smallest Complete Diff & Visibility:** Skip unrequested extras -> reuse codebase/stdlib -> minimum code; grep callers before bug fixes so root causes are fixed once; never cut trust-boundary validation, data-loss safety, security, or accessibility. End any turn that activated skills with `Skills used: <names>`.
- **South Asian Voice-Dictation Input:** Prompts are voice-typed by a South Asian English speaker. Silently strip fillers, auto-correct phonetic mishearings from context, and tolerate STT typos on numbers/NATO tags (`brabo` -> `Bravo`, `to`/`one` -> `2`/`1`).

## 2. Instruction Triage & Interactive Gate
Before editing files, triage by **Ambiguity + Reversibility**. **Universal Question Rule (All Tasks & Skills):** Whenever any task or active skill asks the user a question, offers choices/scopes, or pauses at a confirmation gate (Path A, B, or C), **route through `skills/interactive-gate/SKILL.md` and ALWAYS call `ask_question` (`is_multi_select: true`) in that same turn** (never end with text-only options or NATO-only prompts; use `ask_question`-only for quick Path A forks; use NATO fallback only if `ask_question` is unavailable):
- **Path A (Fast Path):** Clear bugs, tweaks, routine ops, or well-specified multi-file changes. State a 1–3 line assumption/plan and execute immediately.
- **Path B (Interactive Gate):** Underspecified goals, 2+ meaningfully different architectural/UX directions, or one-way doors (schema, storage format, public API, repo split, destructive migration). Do NOT code yet — load `skills/interactive-gate/SKILL.md` (6-lens pushback, D1/D2 tables, `/grill-me`, optional `generative_ui`, same-turn `ask_question`).
- **Path C (Visual Previews & Diagrams — Strictly When Asked):** Load `skills/interactive-gate/references/generative-ui.md` for UI previews, or route diagrams by type: `archify` (standalone HTML explainers -> check `docs/diagrams/*-architecture.json` first, save `.html` strictly to `%USERPROFILE%\Downloads\`), `excalidraw-diagram-skill` (editable `.excalidraw` whiteboards), `d2` (`docs/diagrams/*.d2` -> SVG/HTML), `likec4` (drill-down C4), `teardown` (exploded technical/hardware/EE illustrations).

## 3. Living Docs & Tool Routing Order
- **Read `docs/` Directly:** Read relevant `docs/` files in full when needed. If a root `TEMP_SYNC_*.md` inbox note exists at session start, read it immediately and ask the user for final analysis before folding durable facts into `docs/` and deleting it.
- **Tool Routing Order (Threshold-Based — Automatic When Relevant, Zero Unnecessary Friction):**
  1. **GitNexus MCP & Doc-Impact Graph:** On indexed repos (`gitnexus list_repos`), use `query`/`context` for architecture/callers, `impact` before refactoring shared/public symbols (treat `risk: UNKNOWN` as unresolved and confirm with text search), and `detect_changes` before non-trivial commits (skip trivial 1-file tweaks; run `gitnexus analyze` if stale/missing). Before editing shared symbols, `contracts/`, `initiatives/`, or cross-repo docs, run `python "%USERPROFILE%\.agent-templates\skills\repo-sync\scripts\doc_graph.py" impact <symbol-or-doc>` to locate affected docs across repos. Check `docs/DECISIONS_AND_TRAPS.md` before refactors.
  2. **Context7:** `resolve-library-id` -> `query-docs` before using unfamiliar, fast-moving, or version-sensitive third-party APIs/SDKs (skip stable basics you know cold).
  3. **Serena MCP:** Prefer Serena (`initial_instructions` -> `activate_project` -> `serena_repl` with `s.info(...)`) for symbol-level navigation/refactors in medium/large codebases; direct targeted reads are fine for `<150`-line files, and always read `docs/` directly in full.
  4. **Verification & Security:** Run local linters/security checks (and CI Semgrep SAST where configured in `ci.yml`) when touching auth, network, I/O, shell/subprocess, parsing, or security-sensitive logic.
  5. **Local Ecosystem Services & MCPs (Wake Offline Services On Demand):** Never fail because a local service, server, or app (`ragManager`, `obsidianAgentManager`, `cloudManager`, `deepTutor`, `paradeeTts`, `ollama`, `serverManager`, etc.) is offline — wake it first (`server-manager start <service-id>` e.g. `reg-ragmanager`/`reg-cloudmanager`/`reg-ollama`, or `ecosystem_common.py ensure-obsidian --json` per `skills/ecosystem/SKILL.md` Section 5) and poll `/health` until ready. If started solely as a temporary dependency for the task (and stopped beforehand), stop it cleanly (`server-manager stop <service-id>`) when done. Prefer native MCP tools when ready; if an MCP client cached a dead connection, continue via CLI or authenticated loopback HTTP (`ecosystem-secrets.json`) and tell the user to restart the MCP if needed.
- **Plain Markdown `docs/` Layout (No Rigid Tag DSL or Line Numbers):**
  - `docs/PRODUCT.md` (Intent, UX feel, active features w/ `Verified By:`, wishlist) | `docs/DECISIONS_AND_TRAPS.md` (Pivots, rejected approaches, waivers, traps) | `docs/ARCHITECTURE.md` (Overview, stack rationale, subsystems, extension recipes) | `docs/diagrams/` (Optional human-only Mermaid `.md`/`.canvas`/`.svg`/`.png` — create/update **only when asked**; HTML stays in `Downloads\`).
  - Use plain headings (`### Topic`) and optional `` `path/to/file.ext :: symbolName` `` anchors.
  - **Durable vs. Ephemeral:** Keep/maintain canonical `docs/` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `RUNBOOK.md`, `ECOSYSTEM_GUIDE.md`, reusable weak-model playbooks). Ephemeral notes (`TEMP_PLAN_`, `TEMP_SYNC_`, `TEMP_AUDIT_`, `TEMP_NOTES_`, `HANDOVER.md`) must be folded into canonical `docs/`, verified lossless, and deleted.
- **Project Root `./AGENTS.md` Boundary:** Repo-specific facts only (name, verification mode, stack/commands, layout, 1-line trap warnings). Never duplicate global `AGENTS.md`.

## 4. Git, Repo Classification, Server Lifecycle & Ecosystem
- **Git & Session Sync:** Standard Git & SemVer (`vX.Y.Z`). Always set `GIT_TERMINAL_PROMPT=0` (abort and report auth blocks). At session start and before pushing, compare local vs. `https://github.com/Mostakim2005/<repo>` without overwriting newer local work.
- **Repo Classification:**
  - **GitHub-Backed (Default when remote exists):** `.github/workflows/ci.yml` is authoritative. **Do NOT install heavy runtimes or bloated toolchains locally** — run local checks only if tiny and installed. Use CI artifacts for intermediate builds; save `vX.Y.Z` tag releases (with portable Windows `.exe`) for stable milestones when asked.
  - **Top-Secret Local-Only (No remote):** Confirm if unsure; **NEVER** create a GitHub repo, add a remote, push, or upload externally. Local runtimes and `local-ci.ps1` are authorized.
- **Server Lifecycle:** **Never use an agent daemon (`IsDaemon=true`) for persistent servers** (Ollama, RAG Manager, DeepTutor, Stack services) — manage them via `server-manager`/`ServerManager.exe` or external scripts (short-lived test/benchmark servers stopped when done are allowed).
- **Local Ecosystem Check & Auto-Register:** Before installing tools, bundling JS/WASM/CSS assets, picking localhost ports, or writing custom media/PDF/OCR/app integrations, search existing tools via `skills/ecosystem/SKILL.md` (`ecosystem_tool.py search`/`ports`, `ecosystem-registry.json`, `%LOCALAPPDATA%\SharedLibraries\libraries.json`, `%USERPROFILE%\.local\bin`). Auto-register any new durable app, port, CLI, or SharedLibrary (skip scratch scripts).

## 5. On-Demand Skill Trigger Index (`%USERPROFILE%\.agent-templates\`)
- **Skill-First Gate:** Before any non-trivial task, scan **both** this index **and** the harness `<skills>` list (including third-party/plugin skills: `modern-web-guidance`, `impeccable`, `chrome-devtools`, `systematic-debugging`, `verification-before-completion`, `archify`, `excalidraw-diagram-skill`, `teardown`, `humanizer`, `markitdown`, `liteparse`, `sympy`, `matplotlib`, `uncertainty-and-units`). Read the matching `SKILL.md` first, reconciling with live evidence (note deviations). Auto-apply on Path A; confirm on Path B when 2+ skills compete. Auto-load `uiux-audit` craft sheets (`references/<domain>/GUIDE.md`) + `modern-web-guidance`/`impeccable` on UI edits, `chrome-devtools` for live web/Electron debugging, and Path C diagram skills when asked to visualize.
- `skills/framework-authoring/SKILL.md` — Adding/updating skills, rules, or templates without bloating `AGENTS.md` (`sync_skill_index.py`).
- `skills/interactive-gate/SKILL.md` — Path B ambiguous/one-way-door decisions & `generative_ui`.
- `skills/repo-bootstrap/SKILL.md` — New repo scaffolding/upgrades (`templates/*`: docs, CI, `validate-repo.py`, `doctor.py`).
- `skills/repo-sync/SKILL.md` — Milestone/explicit doc, anchor, `TEMP_SYNC_*.md`, and template sync.
- `skills/docs-update/SKILL.md` — Automatic post-change doc-impact, anchor check, doc-graph index, and RAG sync (`docs_update.py`).
- `skills/ops-kit/SKILL.md` — Milestone `RUNBOOK.md`, `doctor.py`/`doctor.bat`, and repo scripts/skills.
- `skills/ecosystem/SKILL.md` — Local app/port/CLI/`SharedLibraries` lookup, registration, MCP sync & health (`ecosystem_tool.py`, `sync_mcps.py`, `ecosystem_doctor.py`).
- `skills/code-audit/SKILL.md` (`AUDITS.md`) — Modular code, security, perf, data, OSS-reuse, and ROI audits.
- `skills/uiux-audit/SKILL.md` (`UIUX.md`) — UI/UX craft sheets, parity, contrast, and keyboard/ARIA audits.
- `skills/markdown-organizer/SKILL.md` — Lossless Markdown/Obsidian dedupe, repair, and `.bak`-gated cleanup.
- `skills/ci-reports/SKILL.md` — Failed CI artifact downloads (`gh run download`) & `Downloads\` reports.
- `skills/handover/SKILL.md` — Disposable <=40-line `HANDOVER.md` snapshots & weak-model fallback.
- `skills/pref-consolidator/SKILL.md` — Section 8 consolidation & harness sync (`sync-all.ps1`, `run-sync.bat`, `run-extract.bat`).
- `skills/live-progress/SKILL.md` — Two-level ASCII progress (`progress_tracker.py`) for long terminal tasks.
- `skills/free-up-storage/SKILL.md` — Safe Windows disk/cache audit and cleanup.
- `skills/power-profiles/SKILL.md` — Windows CPU frequency/boost profiles (`cool`, `balanced-cap`, `perf-4200`, `stock`).
- `skills/targeted-av-scan/SKILL.md` — Targeted Windows Defender scanner & persistence auditor (`av-scan`).
- `skills/gemini-web/SKILL.md` — Repomix XML export (`codebase.xml`) & safe Git patch apply (`gemini-patches.zip`).
- `skills/android-wireless/SKILL.md` — Wireless ADB connect, `adb reverse`, and phone UI inspection (`adb_wireless.py`).
- `plugins/llm/skills/llm/SKILL.md` — LLM & effort-level comparator via Database Manager (`llm_tool.py`).

## 6. Post-Change Verification & Delivery
1. **Two-Speed Docs & Cross-Repo Cadence:**
   - **Incremental (Continuous — Auto-Activated via `skills/docs-update/SKILL.md`):** When user-facing behavior, APIs/CLIs, architecture, traps, `docs/`, `contracts/`, or `initiatives/` change, automatically run `docs_update.py --repo . --phase pre` to jump directly to affected `doc :: heading (L#)` sections, update affected canonical `docs/`, `./AGENTS.md`, tests, `--json` flags, `/health`, and `validate-repo.py` anchors (skip doc churn on pure internal refactors/typos), fold & delete any task `TEMP_*.md`, then automatically run `docs_update.py --repo . --phase post --wake` to refresh `doc-graph.json` and sync changed docs to `RAG Manager`.
   - **Cross-Repo Sync:** When changing contracts affecting sibling repos (`Integrates With:` / `ecosystem-registry.json`), update the shared contract + drop an untracked root `TEMP_SYNC_<source-repo>.md` per `skills/repo-sync/SKILL.md` (never silently commit/push sibling repos).
   - **Milestones / Releases:** Run `repo-sync` + `ops-kit` to refresh `docs/RUNBOOK.md`, `scripts/doctor.py` + `doctor.bat`, and repo-local scripts/skills (`.agents/skills/<task>/SKILL.md`).
2. **Verify, Auto-Fix, Commit & Deliver:**
   - Check `git status` before staging so secrets/disposables (`.env`, `.ci-logs/`, `.ci-report/`, `HANDOVER.md`, `TEMP_*.md`, `Downloads\` reports) are never committed; never force-push `main`.
   - **GitHub-Backed:** Run available light local checks, **automatically commit and push to `origin`**, watch CI (`gh run list` / `gh run watch`), and auto-fix failures (**max 3 cycles**); if still failing, follow `skills/ci-reports/SKILL.md` and stop.
   - **Top-Secret Local-Only:** Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\local-ci.ps1` + local tests, auto-fixing (**max 3 cycles**), then **automatically commit locally** (**never push**).
   - **Tags & Releases (Strictly When Asked):** Inspect `git log` / `git diff --stat` since the last tag to recommend `X`/`Y`/`Z` SemVer (stay `0.Y.Z` pre-1.0 unless `1.0` requested), **confirm version with user**, run `repo-sync` + `ops-kit` on `X`/`Y` bumps, then tag and push.

## 7. Preference Routing & Harness Sync
- Project-specific rules -> `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`; universal rules -> Section 8 below, then consolidate/sync via `skills/pref-consolidator/SKILL.md` (`sync-all.ps1` / `run-sync.bat` / `run-extract.bat`). When adding new skills or directives to Agents Framework, follow `skills/framework-authoring/SKILL.md` (never bloat `AGENTS.md` with multi-step recipes).

## 8. Live User Preferences (Auto-Captured)
*(All preferences up to 2026-12-03 have been consolidated into Sections 1–7. Append newly discovered universal preferences below as `- [PREF: Slug | YYYY-MM-DD | Category] Rule.`)*
