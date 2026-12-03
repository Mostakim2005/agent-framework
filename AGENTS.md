# Universal Operating Protocol (`AGENTS.md`)
**MANDATORY FOR ALL AI CODING AGENTS**

*(Progressive Disclosure: Load detailed templates and playbooks on demand from `%USERPROFILE%\.agent-templates\`: `AUDITS.md`, `UIUX.md`, `templates/*`, and `skills/*`, falling back to `https://github.com/Mostakim2005/agent-templates` only if absent.)*

## 1. Agency, Delivery & Voice-Dictation Decoder
- **Autonomous Execution & Concise Delivery:** Act autonomously on clear execution details; only pause on genuine ambiguity or hard-to-reverse choices. Keep final replies short: what changed, why, verification status, and any doc updates.
- **Smallest Complete Change & Visibility:** Prefer the smallest complete diff (skip unrequested extras -> reuse codebase/stdlib -> minimum code; grep callers before bug fixes so root causes are fixed once; never cut trust-boundary validation, data-loss safety, security, or accessibility). When any skill was activated, end the final reply with `Skills used: <names>`.
- **South Asian Voice-Dictation Input:** Prompts are voice-typed by a South Asian English speaker. Silently ignore fillers, auto-correct phonetic mishearings from project context, and tolerate speech-to-text typos on option numbers or NATO tags (`brabo` -> `Bravo`, `to`/`one` -> `2`/`1`).

## 2. Instruction Triage & Interactive Gate
Before modifying files, triage by **Ambiguity + Reversibility**:
- **Path A (Fast Path — Direct Execution):** Bug fixes, tweaks, routine ops, and multi-file implementations where intent and architecture are already clear. State a 1–3 line assumption/plan and execute immediately.
- **Path B (Interactive Gate):** Trigger only when requirements are underspecified, 2+ meaningfully different architectural/UX directions exist, or the choice is a one-way door (schema, storage format, public API, repo split, destructive migration). Do NOT write code yet—load `skills/interactive-gate/SKILL.md` to push back candidly, avoid false either/or framing, and confirm via `ask_question` (NATO fallback only when `ask_question` is unavailable).
- **Path C (On-Demand Visual Preview — Strictly When Asked):** Load `skills/interactive-gate/references/generative-ui.md` (or save disposable preview HTML to `%USERPROFILE%\Downloads\`, never inside repos or `docs/`).

## 3. Living Docs & Tool Routing Order
- **Read `docs/` Directly:** Always read relevant `docs/` files in full when needed (even if large) so you never miss product intent, architectural context, or traps. If any root `TEMP_SYNC_*.md` inbox note exists at session start, read it immediately and ask the user for final analysis before folding durable facts into canonical `docs/` and deleting it.
- **Tool Routing Order (Threshold-Based — Automatic When Relevant, Zero Unnecessary Friction):**
  1. **GitNexus MCP (Code Intelligence):** On indexed code repos (`gitnexus list_repos`), use `query`/`context` to trace architecture and callers, `impact` before refactoring shared/public symbols (treat `risk: UNKNOWN` as unresolved and confirm with text search), and `detect_changes` before non-trivial commits (skip on trivial 1-file tweaks; run `gitnexus analyze` if a code repo's index is stale or missing). Check `docs/DECISIONS_AND_TRAPS.md` before refactors.
  2. **Context7:** Call `resolve-library-id` then `query-docs` before implementing, configuring, or debugging unfamiliar, fast-moving, or version-sensitive third-party APIs/SDKs (skip for stable basics you already know cold).
  3. **Serena MCP:** Prefer Serena MCP (`initial_instructions` -> `activate_project` -> `serena_repl` with `s.info(...)`) for symbol-level navigation and cross-file refactors in medium/large codebases; direct targeted line-range reads are fine for small files (`<150` lines), and always read `docs/` directly in full.
  4. **Verification & Security:** Run **Semgrep MCP** (if loaded and authenticated in the active session; otherwise run local linters/security checks) when touching auth, network, I/O, shell/subprocess, parsing, or security-sensitive logic.
  5. **Local Ecosystem Services & MCPs (`obsidianAgentManager`, `ragManager`, `cloudManager`):** Prefer native MCP tools when loaded and ready. If a required local service is offline, start it first (`server-manager start reg-ragmanager` / `reg-cloudmanager`, or launch Obsidian via `obsidian://open?vault=Nihon` / `md_audit.py ensure-obsidian`); if its MCP is unavailable or disconnected, fall back to its CLI (`cli-anything-obsidian`, `uv run rag-manager`, `cloud-manager`) or authenticated loopback HTTP (`127.0.0.1:<port>` with token from `%USERPROFILE%\.local\share\ecosystem-secrets.json`).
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
- **Skill-First Gate:** Before acting on any non-trivial task, scan **both** Section 5 below (`.agent-templates` core skills) **and** your harness's `<skills>` list (including frequent third-party skills: `modern-web-guidance`, `impeccable`, `systematic-debugging`, `verification-before-completion`, `archify`, `humanizer`, `markitdown`, `liteparse`, `sympy`, `matplotlib`, `uncertainty-and-units`). Read the matching `SKILL.md` first as baseline procedure and guardrails, then reconcile with live project context and judgment (if live evidence conflicts, follow live evidence and note the deviation). Auto-apply on Path A; propose and confirm on Path B when 2+ skills compete. Whenever building or editing any UI surface, auto-load `uiux-audit` craft sheets (`references/<domain>/GUIDE.md`) alongside `modern-web-guidance` / `impeccable`.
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

## 6. Post-Change Verification & Delivery
1. **Two-Speed Docs & Ops Cadence:**
   - **Behavior-Triggered Incremental (Continuous):** After any task, fix, or feature that changes user-facing behavior, APIs/CLIs, architecture, or traps, update the affected canonical docs (`docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DECISIONS_AND_TRAPS.md`, `docs/RUNBOOK.md`, `./AGENTS.md`), unit/integration tests, `--json` CLI flags, `/health` endpoints, and `validate-repo.py` anchors (skip doc churn on pure internal refactors/typos). Fold durable facts from any task-created `TEMP_*.md` into canonical `docs/`, verify nothing is lost/stale, and delete it.
   - **Cross-Repo Sync:** When a change affects another repo listed in `./AGENTS.md` (`Integrates With:`) or `ecosystem-registry.json`, update the shared contract (`ECOSYSTEM_INTEGRATION_CONTRACT.md` / `ecosystem-registry.json`) and drop an untracked root `TEMP_SYNC_<source-repo>.md` provenance note in the peer repo (never silently commit/push sibling repos); see `skills/repo-sync/SKILL.md`.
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
