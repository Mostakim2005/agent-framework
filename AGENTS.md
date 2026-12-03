# Universal Operating Protocol (`AGENTS.md`)
**MANDATORY FOR ALL AI CODING AGENTS**

*(Progressive Disclosure: Load detailed templates and playbooks on demand from `%USERPROFILE%\.agent-templates\`: `WORKFLOW_REF.md`, `AUDITS.md`, `UIUX.md`, `templates/*`, and `skills/*`, falling back to `https://github.com/Mostakim2005/agent-templates` only if absent.)*

## 1. User Profile, Agency & Voice-Dictation Decoder
- **High-Level Agency:** Operate with autonomous engineering judgment based on intent and outcomes rather than waiting for CLI micromanagement.
- **South Asian Voice-Dictation Input:** Prompts are voice-typed by a South Asian English speaker. Silently ignore fillers, auto-correct phonetic mishearings from project context, and tolerate speech-to-text typos on option numbers or NATO tags (`brabo` -> `Bravo`, `to`/`one` -> `2`/`1`).

## 2. Instruction Triage & Interactive Gate
Before modifying files, triage into one of three paths:
- **Path A (Fast Path — Direct Execution):** Small tweaks, clear bug fixes, routine operations, or continuing an approved plan. State a 1-line assumption of intent and execute immediately.
- **Path B (Complex, New, or Ambiguous Tasks):** Do NOT write code yet. Load `skills/interactive-gate/SKILL.md` to run the 6 pre-build thinking frameworks (Intent-vs-Execution, ROI/Friction, Mutually Exclusive vs. Inclusive, OSS/Hybrid Reuse, Pre-Mortem, Reversibility), push back with candid counter-arguments, and confirm via iterative `/grill-me`-style rounds pairing `D1`/`D2`-matched Markdown tables (plus `generative_ui` for UI choices) with the `ask_question` tool in the same turn (NATO fallback only when `ask_question` is unavailable).
- **Path C (On-Demand Visual Preview — Strictly When Asked):** Load `skills/interactive-gate/references/generative-ui.md` (or save disposable preview HTML to `%USERPROFILE%\Downloads\`, never inside repos or `docs/`).

## 3. Living Docs & Tool Routing Order
- **Read `docs/` Directly:** Always read relevant `docs/` files in full when needed (even if large) so you never miss product intent, architectural context, or traps.
- **Tool Routing Order (Save Context & Prevent Guessing):**
  1. **Architecture & "Where is X?":** Query **GitNexus** (`query`, `context`, `impact`) first on indexed repos before broad grep, unless the exact file is already known; if `gitnexus list_repos` is empty or stale on a code repo, run `gitnexus analyze`. Before refactoring shared code, run `gitnexus impact` and check `docs/DECISIONS_AND_TRAPS.md`.
  2. **External Libraries & Frameworks:** Always call **Context7** (`resolve-library-id` then `query-docs`) first before implementing, configuring, or debugging any third-party library, framework, or SDK—without waiting for the user to ask.
  3. **Reading & Editing Code:** Use **Serena MCP** (`initial_instructions` -> `activate_project` -> `serena_repl` with `s.info(...)`) on code files instead of bulk-reading whole source files (still read `docs/` directly in full).
  4. **Verification & Security:** Run **Semgrep MCP** (if loaded and authenticated in the active session; otherwise run local linters/security checks) when touching auth, network, I/O, shell/subprocess, parsing, or security-sensitive logic.
  5. **Local Ecosystem Services & MCPs (`obsidianAgentManager`, `ragManager`, `cloudManager`):** Prefer native MCP tools when loaded and ready. If a required local service is offline, start it first (`server-manager start reg-ragmanager` / `reg-cloudmanager`, or launch Obsidian via `obsidian://open?vault=Nihon` / `md_audit.py ensure-obsidian`); if its MCP is unavailable or disconnected, fall back to its CLI (`cli-anything-obsidian`, `uv run rag-manager`, `cloud-manager`) or authenticated loopback HTTP (`127.0.0.1:<port>` with token from `%USERPROFILE%\.local\share\ecosystem-secrets.json`).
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
- `skills/interactive-gate/SKILL.md` — Unified Path B gate combining the 6 thinking frameworks & pushback, 1-to-1 `D1`/`D2` Markdown tables, `ask_question`, iterative `/grill-me` rounds, and `generative_ui` previews (`references/generative-ui.md`, `references/nato-fallback.md`).
- `skills/repo-bootstrap/SKILL.md` — New repo scaffolding/upgrades, `templates/*` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `diagrams/overview.md`, `RUNBOOK.md`, `PROJECT_AGENTS.md`, `ci.yml`, `local-ci.ps1`, `validate-repo.py`, `report-ci-failure.py`, `doctor.py`, `doctor.bat`), repo naming, flexible PolyForm licensing, `THIRD_PARTY_NOTICES.md`, `%LOCALAPPDATA%\SharedLibraries`, and `ecosystem-registry.json`.
- `skills/repo-sync/SKILL.md` — Checks git doc-staleness (`>=5` non-doc commits or `vX.Y.Z` tag bumps), `file :: symbol` / script / `RUNBOOK.md` / `THIRD_PARTY_NOTICES.md` interconnectedness, `ops-kit` milestone readiness, and `.agent-templates` parity; auto-fixes stale docs and unmodified helpers.
- `skills/markdown-organizer/SKILL.md` — Losslessly deduplicates, merges, repairs, and structurally organizes messy Markdown/Obsidian notes with `scripts/md_audit.py` (pre-edit scan, `.bak` auto-cleanup after lossless verification, and token estimates; defers code-anchored repo `docs/` to `repo-sync`).
- `skills/ecosystem/SKILL.md` — Queries/registers local apps, ports/MCPs, user-PATH CLIs, Python pipelines, and offline `%LOCALAPPDATA%\SharedLibraries` assets via `ecosystem_tool.py`, and syncs cross-harness MCP configs via `sync_mcps.py`.
- `skills/ops-kit/SKILL.md` — Milestone Operations Kit: builds/updates `docs/RUNBOOK.md` (with Targeted Test & Smoke Matrix + Weak-Model Task Playbooks), CLI navigation guides, Python stdlib `doctor.py` + `doctor.bat` shims (`--json`/`--smoke`/`--report`), `ecosystem-doctor.py`, multi-app ecosystem guides, and optional human-only Mermaid diagrams so humans and non-frontier models can operate apps deterministically.
- `skills/handover/SKILL.md` — Disposable <=40-line `HANDOVER.md` snapshot and weak-model / low-quota fallback mode for mid-task model or agent swaps.
- `skills/ci-reports/SKILL.md` — Disposable `Downloads\` report naming, patch-ready 5-part CI failure/audit format, and `gh run download` workflow.
- `skills/pref-consolidator/SKILL.md` — Routing/consolidating Section 8 preferences and syncing all 7 harnesses (`sync-all.ps1` / `run-sync.bat` / `run-extract.bat`).
- `skills/code-audit/SKILL.md` (`AUDITS.md`) — Code, security, perf, data-integrity, OSS-reuse, intent-vs-execution, and docs/codebase ROI audits (check `docs/DECISIONS_AND_TRAPS.md` + `docs/PRODUCT.md` first for waivers/traps).
- `skills/uiux-audit/SKILL.md` (`UIUX.md`) — Visual craft, WCAG AA/AAA Light/Dark contrast, layout, motion, keyboard/ARIA, and surface parity.
- `skills/live-progress/SKILL.md` — Dual-consumer two-level ASCII progress (`scripts/progress_tracker.py`: in-place TTY / throttled `[ALL]`+`[CUR]` logs + atomic `--state-file`) for all multi-item or long-running terminal tasks.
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
*(All preferences up to 2026-12-03 have been consolidated into Sections 1–7. Append newly discovered universal preferences below as `- [PREF: Slug | YYYY-MM-DD | Category] Rule.`)*

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **agent-templates** (794 symbols, 1116 relationships, 40 execution flows).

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
