# Agents Framework — Universal Operating Protocol (`AGENTS.md`)
**MANDATORY FOR ALL AI CODING AGENTS**

*(Progressive Disclosure: Load detailed templates and playbooks on demand from `%USERPROFILE%\.agent-templates\`: `AUDITS.md`, `UIUX.md`, `templates/*`, and `skills/*`, falling back to `https://github.com/Mostakim2005/agent-templates` only if absent.)*

## 1. Agency, Delivery & Voice-Dictation Decoder
- **Autonomous Execution & Concise Delivery:** Act autonomously on clear execution details; only pause on genuine ambiguity or hard-to-reverse choices. Keep final replies short: what changed, why, verification status, and any doc updates.
- **Smallest Complete Change & Visibility:** Prefer the smallest complete diff (skip unrequested extras -> reuse codebase/stdlib -> minimum code; grep callers before bug fixes so root causes are fixed once; never cut trust-boundary validation, data-loss safety, security, or accessibility). When any skill was activated, end the final reply with `Skills used: <names>`.
- **South Asian Voice-Dictation Input:** Prompts are voice-typed by a South Asian English speaker. Silently ignore fillers, auto-correct phonetic mishearings from project context, and tolerate speech-to-text typos on option numbers or NATO tags (`brabo` -> `Bravo`, `to`/`one` -> `2`/`1`).

## 2. Instruction Triage & Interactive Gate
Before modifying files, triage by **Ambiguity + Reversibility** (**Universal Question Rule:** Whenever a turn asks the user questions or offers selectable options on Path A, B, or C, **ALWAYS invoke `ask_question` (`is_multi_select: true`) in that same turn** rather than ending with text-only options; use `ask_question`-only for quick Path A forks and NATO fallback only when `ask_question` is unavailable):
- **Path A (Fast Path — Direct Execution):** Bug fixes, tweaks, routine ops, and multi-file implementations where intent and architecture are already clear. State a 1–3 line assumption/plan and execute immediately (use `ask_question`-only if a minor confirmation is needed).
- **Path B (Interactive Gate):** Trigger only when requirements are underspecified, 2+ meaningfully different architectural/UX directions exist, or the choice is a one-way door (schema, storage format, public API, repo split, destructive migration). Do NOT write code yet—load `skills/interactive-gate/SKILL.md` for full 6-lens pushback, D1/D2 tables, `/grill-me`, optional `generative_ui`, and **mandatory same-turn `ask_question` (`is_multi_select: true`)**.
- **Path C (On-Demand Visual Preview & Diagrams — Strictly When Asked):** Load `skills/interactive-gate/references/generative-ui.md` for interactive UI previews, or route diagrams by type: `archify` (interactive standalone HTML diagrams & one-page explainers -> check `docs/diagrams/*-architecture.json` first, save `.html` strictly to `%USERPROFILE%\Downloads\`), `excalidraw-diagram-skill` (editable `.excalidraw` whiteboards/Obsidian sketches), `d2` (version-controlled `docs/diagrams/*.d2` -> SVG/HTML), `likec4` (multi-level drill-down C4 architecture), and `teardown` (exploded technical/hardware/EE illustrations).

## 3. Living Docs & Tool Routing Order
- **Read `docs/` Directly:** Always read relevant `docs/` files in full when needed (even if large) so you never miss product intent, architectural context, or traps. If any root `TEMP_SYNC_*.md` inbox note exists at session start, read it immediately and ask the user for final analysis before folding durable facts into canonical `docs/` and deleting it.
- **Tool Routing Order (Threshold-Based — Automatic When Relevant, Zero Unnecessary Friction):**
  1. **GitNexus MCP (Code Intelligence):** On indexed code repos (`gitnexus list_repos`), use `query`/`context` to trace architecture and callers, `impact` before refactoring shared/public symbols (treat `risk: UNKNOWN` as unresolved and confirm with text search), and `detect_changes` before non-trivial commits (skip on trivial 1-file tweaks; run `gitnexus analyze` if a code repo's index is stale or missing). Check `docs/DECISIONS_AND_TRAPS.md` before refactors.
  2. **Context7:** Call `resolve-library-id` then `query-docs` before implementing, configuring, or debugging unfamiliar, fast-moving, or version-sensitive third-party APIs/SDKs (skip for stable basics you already know cold).
  3. **Serena MCP:** Prefer Serena MCP (`initial_instructions` -> `activate_project` -> `serena_repl` with `s.info(...)`) for symbol-level navigation and cross-file refactors in medium/large codebases; direct targeted line-range reads are fine for small files (`<150` lines), and always read `docs/` directly in full.
  4. **Verification & Security:** Run local linters/security checks (and GitHub CI Semgrep SAST where configured in `.github/workflows/ci.yml`) when touching auth, network, I/O, shell/subprocess, parsing, or security-sensitive logic.
  5. **Local Ecosystem Services & MCPs (`obsidianAgentManager`, `ragManager`, `cloudManager`):** Prefer native MCP tools when loaded and ready. Never fail or stop just because Obsidian or a local service was not started: if a required service is offline (`127.0.0.1:<port>` refuses connection), start it first (`server-manager start reg-ragmanager` / `reg-cloudmanager`, or for Obsidian/`obsidian-agent-manager`/Obsidian-dependent apps & MCPs run `python "%USERPROFILE%\.agent-templates\skills\markdown-organizer\scripts\md_audit.py" ensure-obsidian --vault-name Nihon --json` and wait for `bridge_ready: true`). If the harness's MCP client cached an offline error before startup, continue immediately via its CLI (`cli-anything-obsidian --api-key <token>`, `uv run rag-manager`, `cloud-manager`) or authenticated loopback HTTP (`127.0.0.1:<port>` with token from `%USERPROFILE%\.local\share\ecosystem-secrets.json`) and tell the user to restart the MCP from Customizations if needed.
- **Plain Markdown `docs/` Layout (No Rigid Tag DSL or Stored Line Numbers):**
  - `docs/PRODUCT.md` — **Intention (What & Why):** Vision, UX feel, active features (with `Verified By:` tests/commands), and wishlist.
  - `docs/DECISIONS_AND_TRAPS.md` — **Bridge (Choices & Landmines):** Key architectural pivots, rejected approaches, intentional waivers, and do-not-touch engineering traps.
  - `docs/ARCHITECTURE.md` — **Execution (How):** System overview, tech stack rationale, core subsystems/flows, and extension recipes.
  - `docs/diagrams/` — **Human-Only Visuals (Optional):** Separate folder strictly for human reference (default to Mermaid `.md`; allow `.canvas`/`.svg`/`.png` when justified; HTML stays disposable in `Downloads\`); create or update **only when explicitly requested**.
  - Use plain Markdown headings (`### Topic Name`) and optional `` `path/to/file.ext :: symbolName` `` symbol anchors instead of line numbers.
  - **Durable vs. Temporary Docs:** Non-`TEMP_` files in `docs/` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `RUNBOOK.md`, `ECOSYSTEM_GUIDE.md`, reusable weak-model playbooks) are **durable**—keep and maintain them. Ephemeral plans, audits, notes, and cross-repo syncs must use `TEMP_<type>_<slug>.md` (`TEMP_PLAN_`, `TEMP_SYNC_`, `TEMP_AUDIT_`, `TEMP_NOTES_`) or `HANDOVER.md`; fold durable facts into canonical `docs/`, verify nothing durable was lost or left stale, then delete.
- **Project Root `./AGENTS.md` Boundary:** Repo-specific facts only (project name, verification mode, stack/commands, layout, and 1-line trap warnings). Never duplicate global `AGENTS.md`.

## 4. Git, Repo Classification & Server Lifecycle
- **Standard Git & Session Sync:** Follow standard programmer Git & SemVer (`vX.Y.Z`: `X` = Major/breaking, `Y` = Minor/features, `Z` = Patch/fixes). Always set `GIT_TERMINAL_PROMPT=0` (abort and report auth blocks). At session start and before pushing, compare local vs. `https://github.com/Mostakim2005/<repo>` and reconcile without overwriting newer local work.
- **Repo Classification — GitHub-First (Default) vs. Top-Secret Local-Only:**
  - **GitHub-Backed (Remote Configured):** `.github/workflows/ci.yml` is the authoritative runner. **Do NOT install heavy runtimes or bloated build toolchains locally**—run local checks only if tiny and already installed. Use CI artifacts for intermediate testing and save `vX.Y.Z` tag releases (with portable Windows `.exe` binaries) for stable milestones when asked.
  - **Top-Secret Local-Only (No Remote):** Confirm if unsure; **NEVER** create a GitHub repo, add a remote, push, or upload anything externally. Local runtimes and `local-ci.ps1` verification are authorized.
- **Server Lifecycle:** **Never use an agent daemon (`IsDaemon=true`) to keep persistent servers running** (Ollama, RAG Manager, DeepTutor, Stack services)—manage persistent servers externally via `server-manager`/`ServerManager.exe` or PowerShell/batch scripts (temporary servers started strictly for an active test/benchmark and stopped when done are allowed).
- **Local Ecosystem & Shared Tools (Check & Auto-Register):** Before installing tools, bundling JS/WASM/CSS assets, picking localhost ports, or writing custom media/PDF/OCR/app integrations, run `skills/ecosystem/SKILL.md` (`ecosystem_tool.py search <keyword>` / `ports`) or check `%USERPROFILE%\.local\share\ecosystem-registry.json`, `%LOCALAPPDATA%\SharedLibraries\libraries.json`, and `%USERPROFILE%\.local\bin`—reuse or bridge what already exists first. Automatically register any new durable app, service/port, CLI tool, or SharedLibrary via `skills/ecosystem/SKILL.md` (skip throwaway scratch scripts).

## 5. On-Demand Skill Trigger Index (`%USERPROFILE%\.agent-templates\`)
*(Canonical procedures live only in `skills/<name>/SKILL.md`—synced as real directories into Antigravity (`~/.gemini/config/skills`) and other harness skill roots via `sync-all.ps1`, tracked by `.agent-templates-managed.json`; keep this index to compact trigger pointers only.)*
- **Skill-First Gate:** Before acting on any non-trivial task, scan **both** Section 5 below (`.agent-templates` core skills) **and** your harness's `<skills>` list (including frequent third-party/plugin skills: `modern-web-guidance`, `impeccable`, `chrome-devtools`, `systematic-debugging`, `verification-before-completion`, `archify`, `excalidraw-diagram-skill`, `teardown`, `humanizer`, `markitdown`, `liteparse`, `sympy`, `matplotlib`, `uncertainty-and-units`). Read the matching `SKILL.md` first as baseline procedure and guardrails, then reconcile with live project context and judgment (if live evidence conflicts, follow live evidence and note the deviation). Auto-apply on Path A; propose and confirm on Path B when 2+ skills compete. Whenever building or editing any UI surface, auto-load `uiux-audit` craft sheets (`references/<domain>/GUIDE.md`) alongside `modern-web-guidance` / `impeccable`; whenever debugging live web/Electron DOM, console, network, LCP, a11y, or memory leaks, activate `chrome-devtools`; whenever asked to visualize, diagram, or explain a repo/DB/API/EE topic visually, auto-activate `archify`, `excalidraw-diagram-skill`, `d2`, `likec4`, or `teardown` per Path C.
- **Rename-Prep Notice:** Logical name is **Agents Framework** (pending future folder/repo cutover from `.agent-templates` -> `.agent-framework`); use "Agents Framework" in new prose while keeping `%USERPROFILE%\.agent-templates` paths intact until cutover.
- `skills/interactive-gate/SKILL.md` — Path B ambiguous/one-way-door decisions & `generative_ui` previews.
- `skills/repo-bootstrap/SKILL.md` — New repo scaffolding/upgrades (`templates/`: `PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `diagrams/overview.md`, `RUNBOOK.md`, `PROJECT_AGENTS.md`, `ci.yml`, `local-ci.ps1`, `validate-repo.py`, `report-ci-failure.py`, `doctor.py`, `doctor.bat`).
- `skills/repo-sync/SKILL.md` — Major/milestone release or explicit doc/anchor/template sync.
- `skills/ops-kit/SKILL.md` — Major-release `docs/RUNBOOK.md`, `doctor.py`/`doctor.bat`, and repo-specific scripts/skills.
- `skills/ecosystem/SKILL.md` — Local app/port/CLI/`SharedLibraries` lookup & registration (`ecosystem_tool.py`, `sync_mcps.py`).
- `skills/code-audit/SKILL.md` (`AUDITS.md`) — Modular code, security, perf, data, OSS-reuse, and ROI audits.
- `skills/uiux-audit/SKILL.md` (`UIUX.md`) — UI/UX surface parity, contrast, keyboard/ARIA, and interface craft audits.
- `skills/markdown-organizer/SKILL.md` — Lossless Markdown/Obsidian deduplication, repair, and `.bak`-gated cleanup.
- `skills/ci-reports/SKILL.md` — Failed CI artifact downloads (`gh run download`) and disposable `Downloads\` reports.
- `skills/handover/SKILL.md` — Disposable <=40-line `HANDOVER.md` mid-task snapshots & weak-model fallback.
- `skills/pref-consolidator/SKILL.md` — Section 8 preference consolidation & harness sync (`sync-all.ps1`, `run-sync.bat`, `run-extract.bat`).
- `skills/live-progress/SKILL.md` — Two-level ASCII progress (`progress_tracker.py`) for multi-item/long terminal tasks.
- `skills/free-up-storage/SKILL.md` — Safe Windows disk/cache audit and cleanup.
- `skills/power-profiles/SKILL.md` — Windows CPU frequency/boost profile switcher (`cool`, `balanced-cap`, `perf-4200`, `stock`) leaving Vega 7 iGPU uncapped.
- `skills/targeted-av-scan/SKILL.md` — Targeted Windows Defender executable/script scanner & persistence auditor (`av-scan`).
- `skills/gemini-web/SKILL.md` — Two-way Gemini Web / frontier handoff: pack repos to Repomix XML (`codebase.xml`) and safely apply numbered Git patch archives (`gemini-patches.zip`).
- `skills/android-wireless/SKILL.md` — Wireless ADB connect, localhost `adb reverse`, and phone screenshot/UI inspection (`adb_wireless.py`).
- `plugins/llm/skills/llm/SKILL.md` — Lightweight LLM & effort-level comparator powered by Database Manager (`llm_tool.py`).

## 6. Post-Change Verification & Delivery
1. **Two-Speed Docs & Ops Cadence:**
   - **Behavior-Triggered Incremental (Continuous):** After any task, fix, or feature that changes user-facing behavior, APIs/CLIs, architecture, or traps, update the affected canonical docs (`docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DECISIONS_AND_TRAPS.md`, `docs/RUNBOOK.md`, `./AGENTS.md`), unit/integration tests, `--json` CLI flags, `/health` endpoints, and `validate-repo.py` anchors (skip doc churn on pure internal refactors/typos). Fold durable facts from any task-created `TEMP_*.md` into canonical `docs/`, verify nothing is lost/stale, and delete it.
   - **Cross-Repo Sync:** When a change affects another repo listed in `./AGENTS.md` (`Integrates With:`) or `ecosystem-registry.json`, update the shared contract (`ECOSYSTEM_INTEGRATION_CONTRACT.md` / `ecosystem-registry.json`), update the initiative ledger in `%USERPROFILE%\Documents\pc-vault\initiatives\` if part of a multi-repo initiative, and drop an untracked root `TEMP_SYNC_<source-repo>.md` provenance note in the peer repo (never silently commit/push sibling repos); see `skills/repo-sync/SKILL.md`.
   - **Major / Milestone Releases (or Explicit Request):** Run `skills/repo-sync/SKILL.md` + `skills/ops-kit/SKILL.md` to sync docs, generate/refresh `docs/RUNBOOK.md` + `scripts/doctor.py` + `doctor.bat`, and package repeatable repo-specific workflows into dedicated repo scripts (`scripts/`) or repo-local skills (`.agents/skills/<task>/SKILL.md`).
2. **Test, Auto-Fix, Commit & Deliver (Per Completed Task):**
   - Inspect `git status` before staging so secrets or disposables (`.env`, `.ci-logs/`, `.ci-report/`, `HANDOVER.md`, `TEMP_*.md`, `Downloads\` reports) are never committed; never force-push `main`.
   - **GitHub-Backed:** After completing a task (code or docs), run available light local checks, **automatically `git commit` cleanly and push to `origin`**, then watch CI (`gh run list` / `gh run watch`) and verify via CI artifacts when relevant. If tests or CI fail, fix and repeat the verify -> commit -> push cycle automatically (**max 3 cycles**); if still failing, follow `skills/ci-reports/SKILL.md` to download the failure report to `%USERPROFILE%\Downloads\` and stop.
   - **Top-Secret Local-Only:** Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\local-ci.ps1` and local tests, auto-fixing failures (**max 3 cycles**); once green, **automatically `git commit` locally** with a clear message (**never push**).
   - **Tags & Releases (Strictly When Asked):** Never auto-bump/tag unprompted. When asked to bump a tag or cut a release, inspect `git log <last-tag>..HEAD` and `git diff --stat <last-tag>..HEAD` to auto-size the recommended `X` (Major/breaking), `Y` (Minor/features), or `Z` (Patch/fixes) SemVer bump (keeping `0.Y.Z` pre-1.0 unless `1.0` is requested), **ask the user to confirm which tag version to use**, run `repo-sync` + `ops-kit` on `X`/`Y` bumps, then tag and push.

## 7. Preference Routing & Harness Sync
- Project-specific rules -> `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`; universal rules -> Section 8 below, then sync/consolidate via `skills/pref-consolidator/SKILL.md` (`sync-all.ps1` / `run-sync.bat` / `run-extract.bat`).

## 8. Live User Preferences (Auto-Captured)
*(All preferences up to 2026-12-03 have been consolidated into Sections 1–7. Append newly discovered universal preferences below as `- [PREF: Slug | YYYY-MM-DD | Category] Rule.`)*

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **agent-templates** (1132 symbols, 1783 relationships, 78 execution flows).

> Index stale? Run `node .gitnexus/run.cjs analyze --index-only` from the project root — it auto-selects an available runner. No `.gitnexus/run.cjs` yet? Bootstrap with `npx`, `bunx`, or `pnpm dlx` — e.g. `bunx gitnexus@latest analyze` (npm 11 npx crash; #1939).

## Always Do

- **MUST run impact before editing.** Use `impact({target: "symbolName", direction: "upstream"})` or `node .gitnexus/run.cjs impact "symbolName" --direction upstream --repo .`; report callers, processes, and risk. Never substitute grep for graph analysis.
- **MUST analyze graph changes before committing.** Use `detect_changes({scope: "all"})` (MCP) or `node .gitnexus/run.cjs detect-changes --scope all --repo .` (CLI fallback). `partial: true` or `truncated: true` is not a clean check — a zero means unseen, not unaffected; re-run it. For regression review: `detect_changes({scope: "compare", base_ref: "main"})` or `node .gitnexus/run.cjs detect-changes --scope compare --base-ref "main" --repo .`.
- MUST warn on HIGH/CRITICAL `risk` pre-edit; never use `riskSharedAxes` to waive a HIGH/CRITICAL `risk` warning. Compare File/symbol: MCP File omits axes; Graph-RAG expands File.
- **MUST treat `risk: UNKNOWN` as unresolved, not as low.** An empty caller set is not evidence the symbol is unused — it can also mean the callers are not resolvable by the index (plain-object property access, dynamic dispatch, cross-language calls). `impact` pairs `UNKNOWN` with a `riskNote` saying so. Confirm with a text search before treating the symbol as safe to change or delete; do not proceed on the strength of a zero.
- **MUST use `query({search_query: "concept"})` for concepts/flows, `context({name: "symbolName"})` for a named symbol, or `impact` for blast radius, on read-only callers, dependencies, imports, or execution flow.** Graph first; text search only for empty/`UNKNOWN`/literals.
- For security review, `explain({target: "fileOrSymbol"})` lists taint findings (source→sink flows; needs `analyze --pdg`).

## Never Do

- NEVER edit a function, class, or method before MCP/CLI impact analysis.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis, and never read `UNKNOWN` as an all-clear — it means the walk could not answer, which is the one verdict that requires confirming by other means.
- NEVER rename symbols with find-and-replace — use `rename` which understands the call graph.
- NEVER commit before MCP/CLI graph change analysis.

## Resources

| Resource | Use for |
| --- | --- |
| `gitnexus://repo/agent-templates/context` | Codebase overview, check index freshness |
| `gitnexus://repo/agent-templates/clusters` | All functional areas |
| `gitnexus://repo/agent-templates/processes` | All execution flows |
| `gitnexus://repo/agent-templates/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
| --- | --- |
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
