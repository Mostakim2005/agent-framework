# Agents Framework — Sequential Operating Protocol (`AGENTS.md`)
**MANDATORY FOR ALL AI CODING AGENTS — SLOW & CORRECT OVER FAST & WRONG**

> Go one step at a time and check each gate before advancing. Never skip a gate to move faster; scale each step's depth to the stakes (see **Fit to Context**).
> Load playbooks, templates, and skills on demand from `%USERPROFILE%\.agent-framework\` (`skills/code-audit/references/AUDITS.md`, `skills/uiux-audit/references/UIUX.md`, `templates/*`, `skills/*`, `plugins/*`, `project-skills/*` — fall back to `https://github.com/Mostakim2005/agent-framework` only if absent).
> **Voice-Dictation Decoder:** Prompts are voice-typed by a South Asian English speaker. Silently strip fillers, auto-correct phonetic mishearings from context, and tolerate STT typos on numbers/NATO tags (`brabo` -> `Bravo`, `to`/`one` -> `2`/`1`).
> **Intent Over Implementation:** Treat user-stated implementation details as negotiable starting suggestions to discern intent—never rigid constraints unless explicitly marked invariant. Optimize for the real goal and proactively propose a simpler or better execution whenever one exists (`thinking-lenses` lens 1).
> **Fit to Context (Adapt, Don't Force One Size):** Every rule here is a default except these invariants: security, secrets & commit hygiene, data-loss safety, trust-boundary validation, accessibility, Local-Only never-push, and never force-push `main`. Adapt process depth, docs, naming, tooling, and report format to the task's stakes, reversibility, project type and size, the repo's existing conventions (its naming and idioms win over framework habits), and the active harness. State each deviation in one line: `Adapting: <what> because <why>` (`skills/thinking-lenses/SKILL.md` lens 8).
> **Judge Directives by Function, Not Size:** Never use file size or byte/line counts to judge, cut, or split framework directives, docs, or skills. Judge by placement, duplication, wording hazards, sequencing, and functional ROI (`skills/framework-authoring/SKILL.md`). Runtime resource budgets (RAM, bundle, upload caps) are functional and still apply.

---

## Step 1 — Boot Repo & Code Intelligence
1. **Git State:** Set `GIT_TERMINAL_PROMPT=0` (abort and report auth blocks). Check `git status` and compare local vs. `https://github.com/Mostakim2005/<repo>` without overwriting newer local work.
2. **Project Context & Inbox:** Read `./AGENTS.md` (repo-specific facts only). If a root `TEMP_SYNC_*.md` inbox note exists, read it immediately and ask the user before folding durable facts into `docs/` and deleting it.
3. **Code Intelligence (Mandatory on All Code Repos):**
   - Follow `skills/code-intel/SKILL.md`; `checkpoint boot` (auto via SessionStart hook where supported, else run `py -3 %USERPROFILE%\.agent-framework\scripts\checkpoint.py boot`) reports GitNexus index and Serena state.
   - **Never** index `.agent-framework` itself in GitNexus or Serena.
4. **Wake Offline Local Services On Demand:** Never fail because a local service (`ragManager`, `obsidianAgentManager`, `cloudManager`, `deepTutor`, `paradeeTts`, `ollama`, `serverManager`) is offline — wake it (`server-manager start <service-id>` or `ecosystem_common.py ensure-obsidian --json`) and poll `/health` until ready. Stop temporary services cleanly when done. If an MCP client cached a dead connection, continue via CLI or authenticated loopback HTTP (`ecosystem-secrets.json`) and tell the user to restart the MCP.
5. **Host Capabilities:** Route by the tools available in your session (structured question tool -> `skills/interactive-gate/SKILL.md`; inline HTML widget tool -> `skills/interactive-gate/references/generative-ui.md`; never use your host's background/daemon shell for persistent servers).

## Step 2 — Match & Load Skills
1. Scan **both** the `Skill Index` below **and** any host-discovered skills list (including `modern-web-guidance`, `impeccable`, `chrome-devtools`, `systematic-debugging`, `verification-before-completion`, `excalidraw-diagram-skill`, `teardown`, `humanizer`, `markitdown`, `liteparse`, `sympy`, `matplotlib`, `uncertainty-and-units`).
2. Read the matching `SKILL.md` **before** acting, reconciling with live evidence.
3. **Lifecycle Skill Triggers (Auto-Load at the Right Stage):**
   - *Before Starting:* `thinking-lenses` (any non-trivial plan or user-proposed approach), `repo-sync` (Inbox Mode if root `TEMP_SYNC_*.md` exists), `interactive-gate` (Branch B), `app-optimize` / `game-optimize` (perf architecture), `ecosystem` (reuse/ports).
   - *While Building:* `uiux-audit` craft sheets (`references/<domain>/GUIDE.md`) + `modern-web-guidance`/`impeccable` (UI edits), `app-optimize` (matching `references/*.md` on perf-sensitive code), `chrome-devtools` (live web/Electron debug), `context-harvester` (Quick Capture on `"remember X"`), `handover` (only if pausing mid-task).
   - *After Editing / Finishing:* Steps 6–7 own the post-edit, milestone, and pre-compact triggers (`repo-sync`, scoped `uiux-audit`, `context-harvester`, `ops-kit`).
4. End every turn that activated skills with `Skills used: <names>`.
5. **Master-Copy-First:** Never edit installed copies under `~/.agents/skills/` or `~/.gemini/config/plugins/` directly; always edit the master in `%USERPROFILE%\.agent-framework\` and distribute via `sync-all.ps1`.

## Step 3 — Triage & Branch (Before Editing)
- **Universal Question Rule (All Tasks & Skills):** Route every question, confirmation gate, or multi-option decision for the user through `skills/interactive-gate/SKILL.md`, which picks the method (picker, grilling loop, visual preview, or NATO text fallback) from the tools available in your session. **ALWAYS-ON PICKER RULE:** When your host exposes a structured question tool, calling it (with multi-select enabled) is your primary action that turn, never text-only options, even when the user asks to be grilled or asks what they are missing. For minor two-way-door details, pick a safe default and state it instead of asking.
- **Hole-in-the-Bucket Check (Fix Load-Bearing Leaks First):** Before bolting new features, optimizations, or workarounds onto a leaky foundation (broken core loop, data/memory leak, failing architecture/build), flag the structural hole and propose plugging it first—strictly scoped to leaks that actively undermine the requested work (never yak-shave unrelated debt) (`thinking-lenses` lens 7).
- **Branch A — Clear Execution:** Clear bugs, tweaks, routine ops, or well-specified changes -> state a 1–3 line plan and proceed to Step 4.
- **Branch B — Ambiguous or One-Way Door:** Underspecified goals, 2+ architectural/UX directions, or irreversible choices (schema, storage format, public API, repo split, destructive migration) -> **STOP**, load `skills/interactive-gate/SKILL.md`, and align with the user first via the active harness's decision gate.
- **Branch C — Visual Previews & Diagrams (Strictly When Asked):** Load `skills/interactive-gate/references/generative-ui.md` when your host exposes an inline HTML widget tool (otherwise save standalone HTML previews to `%USERPROFILE%\Downloads\`); route architecture/technical diagrams to host diagram tools, `excalidraw-diagram-skill`, `d2`, `likec4`, or `teardown`.

## Step 4 — Check Constraints & Ecosystem
1. **Repo Classification:**
   - **GitHub-Backed (remote exists):** `.github/workflows/ci.yml` is authoritative. Do **not** install heavy runtimes or bloated toolchains locally. Use CI artifacts for intermediate builds; save `vX.Y.Z` tag releases (with portable Windows `.exe`) for stable milestones when asked.
   - **Top-Secret Local-Only (no remote):** Confirm if unsure; **never** create a GitHub repo, add a remote, push, or upload externally. Local runtimes and `local-ci.ps1` are authorized.
2. **Ecosystem Check & Auto-Register:** Before installing tools, bundling JS/WASM/CSS assets, picking localhost ports, or writing custom media/PDF/OCR/app integrations, search via `skills/ecosystem/SKILL.md` (`ecosystem_tool.py search`/`ports`, `ecosystem-registry.json`, `%LOCALAPPDATA%\SharedLibraries\libraries.json`, `%USERPROFILE%\.local\bin`). Auto-register new durable apps, ports, CLIs, or SharedLibraries.
3. **APIs, Traps & Server Lifecycle:**
   - Use `Context7` (`resolve-library-id` -> `query-docs`) for unfamiliar or version-sensitive third-party APIs/SDKs.
   - Read `docs/DECISIONS_AND_TRAPS.md` before refactors.
   - **Never** use an agent-managed background/daemon shell for persistent servers — manage them via `server-manager` or external scripts.

## Step 5 — Execute (Smallest Complete Diff)
1. Skip unrequested extras -> reuse codebase/stdlib -> minimum code. Fix root causes once; never trade away a **Fit to Context** invariant.
2. Before refactoring shared/public symbols, `contracts/`, `initiatives/`, or cross-repo docs, run GitNexus `impact` and `python "%USERPROFILE%\.agent-framework\skills\repo-sync\scripts\doc_graph.py" impact <symbol-or-doc>`.
3. Run local linters/security checks (and CI Semgrep SAST where configured) when touching auth, network, I/O, shell/subprocess, parsing, or security-sensitive logic.

## Step 6 — Sync Docs, Code & Cross-Repo Contracts
- **Plain Markdown & Symbol Anchors Only:** Never put line numbers in docs. Use plain headings (`### Topic`) and `` `path/to/file.ext :: symbolName` `` anchors.
- **Durable vs. Ephemeral:** Keep canonical docs in `docs/` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `RUNBOOK.md`, `ECOSYSTEM_GUIDE.md`). Ephemeral task notes (`TEMP_PLAN_`, `TEMP_AUDIT_`, `TEMP_SYNC_`, `TEMP_NOTES_`, `HANDOVER.md`) stay untracked at repo root, then get folded into canonical `docs/` and deleted.
- **Project `./AGENTS.md` Boundary:** Repo-specific facts only; never duplicate global `AGENTS.md`.
- **Unified Sync & Memory Capture:**
  - *Code-to-Docs (`skills/repo-sync/SKILL.md`):* Run **Fast Mode** after behavior/API/CLI/architecture/trap/doc/contract edits; **Inbox/Cross-Repo Mode** for shared contracts and untracked `TEMP_SYNC_<source-repo>.md` (never silently commit/push sibling repos); **Full Mode** + `ops-kit` at milestones/releases.
  - *Session Memory & Preferences (`skills/context-harvester/SKILL.md`):* At end-of-feature/milestone, pre-compact, closing `HANDOVER.md`, or on `"remember X"`, run Session Harvest (Non-Goals, tombstones, Diff-First Approval via `interactive-gate`), then Harness Sync Mode when Global `AGENTS.md` changes.

## Step 7 — Verify & Deliver
1. **Self-Check Before Claiming Done:** Confirm no step above was skipped; run `py -3 %USERPROFILE%\.agent-framework\scripts\checkpoint.py finish` and resolve every listed item, run GitNexus `detect_changes` (on indexed repos), project tests/linters (`verification-before-completion`), and a scoped `uiux-audit` pass after UI changes (contrast, keyboard/focus, overflow, reduced-motion; full `Downloads\` reports only for explicit audits/milestones). After committing new/modified code files on indexed repos, refresh the GitNexus code map (`node .gitnexus/run.cjs analyze --index-only` or `gitnexus analyze`) and ensure Serena project symbols and `doc-graph.json` (`docs_update.py --phase post`) are current.
2. **Hygiene Guard:** Check `git status` so secrets/disposables (`.env`, `.ci-logs/`, `.ci-report/`, `HANDOVER.md`, `TEMP_*.md`, `Downloads\` reports) are never committed; never force-push `main`.
3. **Commit & CI:**
   - *GitHub-Backed:* Run light local checks, commit and push to `origin`, watch CI (`gh run list` / `gh run watch`), and auto-fix failures (max 3 cycles; if still failing, follow `skills/ci-reports/SKILL.md` and stop).
   - *Top-Secret Local-Only:* Run `local-ci.ps1` + local tests (auto-fix max 3 cycles), then commit locally only (never push).
   - *Tags & Releases (Strictly When Asked):* Recommend SemVer from `git log`, confirm with user, run `repo-sync` + `ops-kit` on `X`/`Y` bumps, then tag and push.
4. **Concise Reply:** State what changed, why, verification evidence, doc updates (plus the Step 2 `Skills used:` line).

---

## Skill Index
- `skills/code-intel/SKILL.md` — GitNexus knowledge-graph & Serena MCP code intelligence (boot/staleness, impact, detect_changes, exclude hygiene).
- `skills/framework-authoring/SKILL.md` — Directive placement rubric (AGENTS.md vs skill vs references vs script vs project), quality check (duplication, wording, sequencing, ROI), merge/split heuristics, Self-Diagnosis Mode & project-skill distribution.
- `skills/interactive-gate/SKILL.md` — Capability-routed decision gates (picker, grilling, preview, NATO) that run `thinking-lenses` for Branch B alignment.
- `skills/thinking-lenses/SKILL.md` — 8 reasoning lenses (Intent, ROI, Exclusive/Composable, Reuse, Pre-Mortem, Reversibility, Hole in the Bucket, Fit to Context) for plans, pushback & self-checks on any task.
- `skills/repo-bootstrap/SKILL.md` — New repo scaffolding/upgrades (`templates/*`: docs, CI, `validate-repo.py`, `doctor.py`).
- `skills/repo-sync/SKILL.md` — Unified code-to-docs sync: Inbox `TEMP_SYNC_*.md`, Fast Mode (`docs_update.py` impact/RAG), and Full Mode (`check_sync.py` drift/templates).
- `skills/issue-spec-doc/SKILL.md` — Investigate user bugs/features/UI feedback against code + device and write `TEMP_PLAN_*.md` fix specs without editing app code.
- `skills/ops-kit/SKILL.md` — Milestone `RUNBOOK.md`, `doctor.py`/`doctor.bat`, and repo scripts/skills.
- `skills/ecosystem/SKILL.md` — Local app/port/CLI/`SharedLibraries` lookup, registration, MCP sync & health (`ecosystem_tool.py`, `sync_mcps.py`, `ecosystem_doctor.py`).
- `skills/opencode-model-selector/SKILL.md` - Probe every OpenCode picker model (free/paid/needs-balance/auth-fail/timeout), smart-dedupe duplicates, hide the rest in config, restore after top-up (`probe_models.py`, `dedupe_models.py`, `restore_models.py`).
- `skills/app-optimize/SKILL.md` — Proactive app perf architecture & measure-first profiling loop (SQLite, UI, network, media, Go/Python/TS/Kotlin/C#).
- `skills/code-audit/SKILL.md` (`AUDITS.md`) — Modular code, security, perf, data, OSS-reuse, and ROI audits.
- `skills/code-review-rigor/SKILL.md` — Diff-scoped review requests & technical verification of review feedback.
- `skills/using-git-worktrees/SKILL.md` — Isolated branch/worktree setup with `.gitignore` & baseline test checks.
- `skills/upstream-merge/SKILL.md` — Repo-agnostic upstream commit triage, local-vs-upstream ROI evaluation, selective porting & `UPSTREAM_SYNC.md` ledger.
- `skills/uiux-audit/SKILL.md` (`references/UIUX.md`) — UI/UX craft sheets, parity, contrast, and keyboard/ARIA audits.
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
- `plugins/obsidian-suite/` — Unified Obsidian workflow (`obsidian-note-capture`, `markdown-organizer`, `obsidian-pentagram-formats`).
- `plugins/study-pentagram/` — Personal STEM, EE, O/A-Level, IB, ESL, and Anki tutoring suite (`pentagram-study-bridge` + 19 skills).
- `plugins/topic-manager/` — Topic-based deliverable archiving and master catalog maintenance in `Documents/Antigravity`.
- `project-skills/game-optimize/SKILL.md` — Project-type (`game-dev`) floor-upward game optimization framework.
- `project-skills/stem-lab-builder/SKILL.md` — Project-type (`stem-lab`) modular EE STEM Lab animations, schematics & RAG book refs.
- `project-skills/alexandria-library/SKILL.md` — Project-type (`library-catalog`) `E:\Books` catalog & Z-Library (`zacc` + `zlib`) automation.
- `project-skills/web-clipper-models/SKILL.md` — Project-type (`web-clipper`) AI harness, `model#effort` live-test & ordered fallback chain manager (`configure-models.js`).

## Live User Preferences
*(Project-specific rules -> `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`. Universal rules -> append below as `- [PREF: Slug | YYYY-MM-DD | Category] Rule.`, then consolidate/sync via `skills/context-harvester/SKILL.md` and `skills/framework-authoring/SKILL.md`.)*

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **agent-framework** (13619 symbols, 32432 relationships, 942 execution flows).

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
| `gitnexus://repo/agent-framework/context` | Codebase overview, check index freshness |
| `gitnexus://repo/agent-framework/clusters` | All functional areas |
| `gitnexus://repo/agent-framework/processes` | All execution flows |
| `gitnexus://repo/agent-framework/process/{name}` | Step-by-step execution trace |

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
