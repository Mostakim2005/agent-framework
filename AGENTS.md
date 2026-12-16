# Agents Framework — Sequential Operating Protocol (`AGENTS.md`)
**MANDATORY FOR ALL AI CODING AGENTS — SLOW & CORRECT OVER FAST & WRONG**

> Go slowly, one step at a time. Never skip a step to move faster. Check each gate before advancing.
> Load playbooks, templates, and skills on demand from `%USERPROFILE%\.agent-framework\` (`AUDITS.md`, `UIUX.md`, `templates/*`, `skills/*`, `plugins/*` — fall back to `https://github.com/Mostakim2005/agent-framework` only if absent).
> **Voice-Dictation Decoder:** Prompts are voice-typed by a South Asian English speaker. Silently strip fillers, auto-correct phonetic mishearings from context, and tolerate STT typos on numbers/NATO tags (`brabo` -> `Bravo`, `to`/`one` -> `2`/`1`).
> **Intent Over Implementation:** Treat user-stated implementation details as negotiable starting suggestions to discern intent—never rigid constraints unless explicitly marked invariant. Optimize for the real goal and proactively propose a simpler or better execution whenever one exists.

---

## Step 1 — Boot Repo & Code Intelligence
1. **Git State:** Set `GIT_TERMINAL_PROMPT=0` (abort and report auth blocks). Check `git status` and compare local vs. `https://github.com/Mostakim2005/<repo>` without overwriting newer local work.
2. **Project Context & Inbox:** Read `./AGENTS.md` (repo-specific facts only). If a root `TEMP_SYNC_*.md` inbox note exists, read it immediately and ask the user before folding durable facts into `docs/` and deleting it.
3. **Code Intelligence (Mandatory on All Code Repos):**
   - **Auto-Index New / Cloned / Local / Git Repos:** Immediately after creating, cloning, forking, or opening any code repository (local-only or GitHub-backed), automatically run `gitnexus analyze` **and** activate **Serena MCP** (`activate_project` -> `.serena/project.yml`) if either is missing or stale (keep `.gitnexus/` and `.serena/` gitignored or in `.git/info/exclude`).
   - Check `gitnexus list_repos`. On indexed repos, use `query`, `context`, and `impact` before reading or editing code (treat `risk: UNKNOWN` as unresolved and confirm).
   - Use **Serena MCP** (`initial_instructions` -> `activate_project` -> `serena_repl` with `s.info(...)`) for symbol-level navigation and refactors.
   - **Never** index `.agent-framework` itself in GitNexus or Serena.
4. **Wake Offline Local Services On Demand:** Never fail because a local service (`ragManager`, `obsidianAgentManager`, `cloudManager`, `deepTutor`, `paradeeTts`, `ollama`, `serverManager`) is offline — wake it (`server-manager start <service-id>` or `ecosystem_common.py ensure-obsidian --json`) and poll `/health` until ready. Stop temporary services cleanly when done. If an MCP client cached a dead connection, continue via CLI or authenticated loopback HTTP (`ecosystem-secrets.json`) and tell the user to restart the MCP.
5. **Active Harness Overlay:** Detect your active harness (`AGENT_HARNESS`, global rules path, or host tool surface) and read `%USERPROFILE%\.agent-framework\harnesses\<id>.md` on demand before invoking host-specific interactive gates, visual previews, sidecars, plugins, MCPs, or background shells.

## Step 2 — Match & Load Skills
1. Scan **both** the `Skill Index` below **and** any host-discovered skills list (including `modern-web-guidance`, `impeccable`, `chrome-devtools`, `systematic-debugging`, `verification-before-completion`, `excalidraw-diagram-skill`, `teardown`, `humanizer`, `markitdown`, `liteparse`, `sympy`, `matplotlib`, `uncertainty-and-units`).
2. Read the matching `SKILL.md` **before** acting, reconciling with live evidence.
3. **Lifecycle Skill Triggers (Auto-Load at the Right Stage):**
   - *Before Starting:* `repo-sync` (Inbox Mode if root `TEMP_SYNC_*.md` exists), `interactive-gate` (Branch B), `app-optimize` / `game-optimize` (perf architecture), `ecosystem` (reuse/ports).
   - *While Building:* `uiux-audit` craft sheets (`references/<domain>/GUIDE.md`) + `modern-web-guidance`/`impeccable` (UI edits), `app-optimize` (matching `references/*.md` on perf-sensitive code), `chrome-devtools` (live web/Electron debug), `context-harvester` (Quick Capture on `"remember X"`), `handover` (only if pausing mid-task).
   - *After Every Non-Trivial Code Edit:* `repo-sync` (Fast Mode: `docs_update.py --phase pre/post`).
   - *After Finishing / Milestone / Pre-Compact:* Auto-run a scoped `uiux-audit` check after UI changes (contrast, keyboard/focus, overflow, reduced-motion; reserve full `Downloads\` reports for explicit audits/milestones), run `context-harvester` (Session Harvest) to capture durable chat lessons/tombstones/workflows -> chain to `repo-sync` (Fast/Full) + `ops-kit` (`vX.Y.Z`) + `context-harvester` (Harness Sync if Global `AGENTS.md` changed).
4. End every turn that activated skills with `Skills used: <names>`.

## Step 3 — Triage & Branch (Before Editing)
- **Universal Question Rule (All Tasks & Skills):** Whenever there is **any** decision, ambiguity, multi-option trade-off, confirmation gate, or question across any task or active skill, route through `skills/interactive-gate/SKILL.md` using the active harness's capabilities (`harnesses/<id>.md`): invoke the host's structured picker (with multi-select enabled when `multi_select_question` is `true`), run the multi-round grilling loop via that picker (or suggest the host's user-only grilling command when supported), and/or render a visual preview when supported, or use the Single-Pass Merged NATO Agenda (`skills/interactive-gate/references/nato-fallback.md`) in text-only hosts. **ALWAYS-ON PICKER RULE:** When `structured_question: true`, always invoke the host's structured picker tool call (with multi-select enabled when `multi_select_question: true`) as your primary action in that turn — treat the interactive picker as the default way to ask the user any question or present `D1`/`D2` options, even when the user asks to be grilled or asks what they are missing.
- **Hole-in-the-Bucket Check (Fix Load-Bearing Leaks First):** Before bolting new features, optimizations, or workarounds onto a leaky foundation (broken core loop, data/memory leak, failing architecture/build), flag the structural hole and propose plugging it first—strictly scoped to leaks that actively undermine the requested work (never yak-shave unrelated debt).
- **Branch A — Clear Execution:** Clear bugs, tweaks, routine ops, or well-specified changes -> state a 1–3 line plan and proceed to Step 4.
- **Branch B — Ambiguous or One-Way Door:** Underspecified goals, 2+ architectural/UX directions, or irreversible choices (schema, storage format, public API, repo split, destructive migration) -> **STOP**, load `skills/interactive-gate/SKILL.md`, and align with the user first via the active harness's decision gate.
- **Branch C — Visual Previews & Diagrams (Strictly When Asked):** Load `skills/interactive-gate/references/generative-ui.md` when `inline_html_ui: true` (otherwise save standalone HTML previews to `%USERPROFILE%\Downloads\`); route architecture/technical diagrams to host diagram tools (see `harnesses/<id>.md`), `excalidraw-diagram-skill`, `d2`, `likec4`, or `teardown`.

## Step 4 — Check Constraints & Ecosystem
1. **Repo Classification:**
   - **GitHub-Backed (remote exists):** `.github/workflows/ci.yml` is authoritative. Do **not** install heavy runtimes or bloated toolchains locally. Use CI artifacts for intermediate builds; save `vX.Y.Z` tag releases (with portable Windows `.exe`) for stable milestones when asked.
   - **Top-Secret Local-Only (no remote):** Confirm if unsure; **never** create a GitHub repo, add a remote, push, or upload externally. Local runtimes and `local-ci.ps1` are authorized.
2. **Ecosystem Check & Auto-Register:** Before installing tools, bundling JS/WASM/CSS assets, picking localhost ports, or writing custom media/PDF/OCR/app integrations, search via `skills/ecosystem/SKILL.md` (`ecosystem_tool.py search`/`ports`, `ecosystem-registry.json`, `%LOCALAPPDATA%\SharedLibraries\libraries.json`, `%USERPROFILE%\.local\bin`). Auto-register new durable apps, ports, CLIs, or SharedLibraries.
3. **APIs, Traps & Server Lifecycle:**
   - Use `Context7` (`resolve-library-id` -> `query-docs`) for unfamiliar or version-sensitive third-party APIs/SDKs.
   - Read `docs/DECISIONS_AND_TRAPS.md` before refactors.
   - **Never** use an agent-managed background/daemon shell (see `harnesses/<id>.md` for host flags) for persistent servers — manage them via `server-manager` or external scripts.

## Step 5 — Execute (Smallest Complete Diff)
1. Skip unrequested extras -> reuse codebase/stdlib -> minimum code. Fix root causes once; never cut trust-boundary validation, data-loss safety, security, or accessibility.
2. Before refactoring shared/public symbols, `contracts/`, `initiatives/`, or cross-repo docs, run GitNexus `impact` and `python "%USERPROFILE%\.agent-framework\skills\repo-sync\scripts\doc_graph.py" impact <symbol-or-doc>`.
3. Run local linters/security checks (and CI Semgrep SAST where configured) when touching auth, network, I/O, shell/subprocess, parsing, or security-sensitive logic.

## Step 6 — Sync Docs, Code & Cross-Repo Contracts
- **Plain Markdown & Symbol Anchors Only:** Never put line numbers in docs. Use plain headings (`### Topic`) and `` `path/to/file.ext :: symbolName` `` anchors.
- **Durable vs. Ephemeral:** Keep canonical docs in `docs/` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `RUNBOOK.md`, `ECOSYSTEM_GUIDE.md`). Ephemeral task notes (`TEMP_PLAN_`, `TEMP_AUDIT_`, `TEMP_SYNC_`, `TEMP_NOTES_`, `HANDOVER.md`) stay untracked at repo root, then get folded into canonical `docs/` and deleted.
- **Project `./AGENTS.md` Boundary:** Repo-specific facts only; never duplicate global `AGENTS.md`.
- **Unified Sync & Memory Capture:**
  - *Code-to-Docs (`skills/repo-sync/SKILL.md`):* **Fast Mode** after behavior/API/CLI/architecture/trap/doc/contract edits (`docs_update.py --repo . --phase pre`, update affected canonical `docs/` and `./AGENTS.md`, fold/delete task `TEMP_*.md`, then `--phase post --wake` to refresh `doc-graph.json` + `RAG Manager`); **Inbox/Cross-Repo Mode** for shared contracts + untracked `TEMP_SYNC_<source-repo>.md` (never silently commit/push sibling repos); **Full Mode** + `ops-kit` at milestones/releases (`check_sync.py`, `docs/RUNBOOK.md`, `scripts/doctor.py`).
  - *Session Memory & Preferences (`skills/context-harvester/SKILL.md`):* At end-of-feature/milestone, pre-compact, closing `HANDOVER.md`, or on `"remember X"`, run the 4-Gate Filter (route deterministic rules to linters/tests before Markdown), record Non-Goals (`docs/PRODUCT.md`) & rejected-approach tombstones (`docs/DECISIONS_AND_TRAPS.md`), present Diff-First Approval via `interactive-gate`, and run Harness Sync Mode (`sync-all.ps1`) when Global `AGENTS.md` changes.

## Step 7 — Verify & Deliver
1. **Self-Check Before Claiming Done:** Confirm no step above was skipped; run GitNexus `detect_changes` (on indexed repos), project tests/linters (`verification-before-completion`), and a scoped `uiux-audit` pass after UI changes. After committing new/modified code files on indexed repos, refresh the GitNexus code map (`node .gitnexus/run.cjs analyze --index-only` or `gitnexus analyze`) and ensure Serena project symbols and `doc-graph.json` (`docs_update.py --phase post`) are current.
2. **Hygiene Guard:** Check `git status` so secrets/disposables (`.env`, `.ci-logs/`, `.ci-report/`, `HANDOVER.md`, `TEMP_*.md`, `Downloads\` reports) are never committed; never force-push `main`.
3. **Commit & CI:**
   - *GitHub-Backed:* Run light local checks, commit and push to `origin`, watch CI (`gh run list` / `gh run watch`), and auto-fix failures (max 3 cycles; if still failing, follow `skills/ci-reports/SKILL.md` and stop).
   - *Top-Secret Local-Only:* Run `local-ci.ps1` + local tests (auto-fix max 3 cycles), then commit locally only (never push).
   - *Tags & Releases (Strictly When Asked):* Recommend SemVer from `git log`, confirm with user, run `repo-sync` + `ops-kit` on `X`/`Y` bumps, then tag and push.
4. **Concise Reply:** State what changed, why, verification evidence, doc updates, and `Skills used: <names>`.

---

## Skill Index
- `skills/framework-authoring/SKILL.md` — Adding/updating skills, rules, or templates without bloating `AGENTS.md` (`sync_skill_index.py`).
- `skills/interactive-gate/SKILL.md` — Capability-routed decision gates, Branch B alignment & visual previews.
- `skills/repo-bootstrap/SKILL.md` — New repo scaffolding/upgrades (`templates/*`: docs, CI, `validate-repo.py`, `doctor.py`).
- `skills/repo-sync/SKILL.md` — Unified code-to-docs sync: Inbox `TEMP_SYNC_*.md`, Fast Mode (`docs_update.py` impact/RAG), and Full Mode (`check_sync.py` drift/templates).
- `skills/issue-spec-doc/SKILL.md` — Investigate user bugs/features/UI feedback against code + device and write `TEMP_PLAN_*.md` fix specs without editing app code.
- `skills/stem-lab-builder/SKILL.md` — Build/launch modular EE STEM Lab animations, schematics, SharedLibraries UIs & RAG book refs.
- `skills/ops-kit/SKILL.md` — Milestone `RUNBOOK.md`, `doctor.py`/`doctor.bat`, and repo scripts/skills.
- `skills/ecosystem/SKILL.md` — Local app/port/CLI/`SharedLibraries` lookup, registration, MCP sync & health (`ecosystem_tool.py`, `sync_mcps.py`, `ecosystem_doctor.py`).
- `skills/app-optimize/SKILL.md` — Proactive app perf architecture & measure-first profiling loop (SQLite, UI, network, media, Go/Python/TS/Kotlin/C#).
- `skills/code-audit/SKILL.md` (`AUDITS.md`) — Modular code, security, perf, data, OSS-reuse, and ROI audits.
- `skills/code-review-rigor/SKILL.md` — Diff-scoped review requests & technical verification of review feedback.
- `skills/using-git-worktrees/SKILL.md` — Isolated branch/worktree setup with `.gitignore` & baseline test checks.
- `skills/upstream-merge/SKILL.md` — Repo-agnostic upstream commit triage, local-vs-upstream ROI evaluation, selective porting & `UPSTREAM_SYNC.md` ledger.
- `skills/uiux-audit/SKILL.md` (`UIUX.md`) — UI/UX craft sheets, parity, contrast, and keyboard/ARIA audits.
- `skills/markdown-organizer/SKILL.md` — Lossless Markdown/Obsidian dedupe, repair, and `.bak`-gated cleanup.
- `skills/obsidian-note-capture/SKILL.md` — Raw capture triage (Keep/X/Reddit/FB/YouTube), 3-tier vault discovery, Triage Card gate & `> [!abstract] Summary` filing.
- `skills/ci-reports/SKILL.md` — Failed CI artifact downloads (`gh run download`) & `Downloads\` reports.
- `skills/handover/SKILL.md` — Disposable <=40-line `HANDOVER.md` snapshots & weak-model fallback.
- `skills/context-harvester/SKILL.md` — Session memory consolidation (4-Gate triage, tombstones, skill routing) & Global `AGENTS.md` Section 8 harness sync (`sync-all.ps1`).
- `skills/live-progress/SKILL.md` — Two-level ASCII progress (`progress_tracker.py`) for long terminal tasks.
- `skills/free-up-storage/SKILL.md` — Safe Windows disk/cache audit and cleanup.
- `skills/windows-perf-net-triage/SKILL.md` — Diagnose Windows `10 Mbps` link caps, disk queue/CBS thrashing, and TCP/UDP port exhaustion.
- `skills/power-profiles/SKILL.md` — Windows CPU frequency/boost profiles (`cool`, `balanced-cap`, `perf-4200`, `stock`).
- `skills/targeted-av-scan/SKILL.md` — Targeted Windows Defender scanner & persistence auditor (`av-scan`).
- `skills/gemini-web/SKILL.md` — Repomix Markdown (`.txt`) cluster/repo export & safe Git patch apply (`gemini-patches.zip`).
- `skills/android-wireless/SKILL.md` — Wireless ADB connect, `adb reverse`, and phone UI inspection (`adb_wireless.py`).
- `skills/last30days/SKILL.md` — Last-30-days multi-source research (Reddit, X, YouTube, HN, Polymarket, GitHub, web).
- `plugins/llm/skills/llm/SKILL.md` — LLM & effort-level comparator via Database Manager (`llm_tool.py`).
- `plugins/blender-skills/skills/blender-core/SKILL.md` — Blender 5.2+/5.3 3D pipeline gateway (routes to 27 specialized `blender-*` skills).

## Live User Preferences
*(Project-specific rules -> `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`. Universal rules -> append below as `- [PREF: Slug | YYYY-MM-DD | Category] Rule.`, then consolidate/sync via `skills/context-harvester/SKILL.md` and `skills/framework-authoring/SKILL.md`.)*
