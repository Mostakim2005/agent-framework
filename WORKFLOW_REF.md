# Universal Workflow & Template Reference (`WORKFLOW_REF.md`)
On-demand reference paired with `AGENTS.md`. Most procedures also live in focused skills under `%USERPROFILE%\.agent-templates\skills\`.

## 1. Plain-Markdown `docs/` Standard & Codebase Queries
- **Read `docs/` Directly:** Read relevant `docs/` files in full when needed (even if large) so no product intent, decision, or engineering trap is missed.
- **Consult Serena MCP:** When Serena MCP is available, prefer its symbolic LSP tools (`activate_project`, `get_symbols_overview`, `find_symbol`, `find_referencing_symbols`, `replace_symbol_body`, `rename_symbol`) for codebase exploration and edits.
- **Plain Markdown + Optional `::` Anchors:** Use standard Markdown headings (`### Topic Name`) — no rigid `[TYPE: Slug] | Aliases:` syntax, no mandatory `1-Line Summary` lines, and no stored line numbers. Use optional `` `path/to/file.ext :: symbolName` `` symbol anchors where code/test pointers help.
- **4-Doc Roles (`docs/` — Strictly Markdown-Native, Zero HTML):**
  - `docs/PRODUCT.md` (**Intention — What & Why, Invariant**): Vision, UX feel, active features (with `Verified By:` test anchor or CLI smoke command), and wishlist.
  - `docs/DECISIONS_AND_TRAPS.md` (**Bridge — Choices & Landmines**): Key architectural pivots, rejected approaches, intentional waivers, and do-not-touch engineering traps with protected symbol anchors. Never log trivial syntax fixes.
  - `docs/ARCHITECTURE.md` (**Execution Method — How, Replaceable**): Plain-English system overview, tech stack rationale, core subsystems/flows, symbol anchors, and extension recipes.
  - `docs/DIAGRAMS.md` (**Human-Only Mermaid Visuals — Optional**): Separate 4th doc strictly for human readers; create or update **only when explicitly requested**.
  - `docs/RUNBOOK.md` (**Milestone Operations & CLI Guide — Optional**): Created/updated at milestones via `skills/ops-kit/SKILL.md` alongside Python stdlib `scripts/doctor.py` + `.bat` shims so humans and weak/low-quota models can run, navigate, and diagnose apps deterministically.
  - `HANDOVER.md` (**Disposable Mid-Task Snapshot — Optional**): Created via `skills/handover/SKILL.md` only when pausing mid-task or swapping models/agents; delete once the task finishes.
- **Project Root `./AGENTS.md` Boundary:** Repo-specific facts only (project name, verification mode, commands, runtime/ports, layout, and 1-line trap warnings). Never duplicate global `AGENTS.md`.
- **When to Update Docs:** Update `docs/` when user-facing behavior, architecture, or a real trap changes — skip doc updates for trivial edits.

## 2. Repo Naming, Licensing, Shared Libraries & Ecosystem Registry
*(See also `skills/repo-bootstrap/SKILL.md`.)*
- **Naming & Hygiene:** GitHub repos use `kebab-case` (`music-manager`); local folders use `Title Case` with spaces (`Music Manager`); upstream forks preserve exact upstream casing (`DeepTutor`, `GaussBoard`). Keep source modular with strict `.gitignore`; treat `git archive` snapshots as strictly one-time actions.
- **Licensing:** Default `LICENSE` is **PolyForm Noncommercial 1.0.0** (preserve upstream license on forks), **but it is never a blocker**—if reusing code or libraries creates any license conflict, freely change `LICENSE` to whatever compatible license lets the feature ship. Maintain `THIRD_PARTY_NOTICES.md` split into *"Ships inside the app"* and *"Build / test only — not shipped"* with upstream license links.
- **Shared Assets vs. OS-Default Tools:** Keep CLI/runtime tools in OS-default paths (`PATH`, `%USERPROFILE%\.local\bin`, `site-packages`, system SDKs). Store non-auto-discoverable offline JS/WASM assets (`katex`, `tesseract`, `mermaid`, `pdfjs`, `3dmol`, `alpinejs`, `d3`, `threejs`, `vue`, `marked`) once in `%LOCALAPPDATA%\SharedLibraries` (`LOCAL_COMMON_LIBRARIES`) and resolve local apps/ports/toolchains from `%USERPROFILE%\.local\share\ecosystem-registry.json` (`LOCAL_ECOSYSTEM_REGISTRY`), writing JSON as **UTF-8 without BOM**.

## 3. Disposable `Downloads\` & CI Failure Reports
*(See also `skills/ci-reports/SKILL.md`.)*
Write every one-time/disposable report or standalone preview HTML directly to **`%USERPROFILE%\Downloads\<Repo Title Case> - <Short Practical Topic>.md`** (or `<Repo Title Case> - <Topic> Preview.html`, preserving upstream fork casing; never leave disposable outputs in the repo). For CI failure reports, download artifacts flat into `Downloads\` (`gh run download <run-id> -p "ci-failure-report*" -D "%USERPROFILE%\Downloads"`) and include:
1. Repository, branch, commit SHA, and CI run URL
2. Coverage or Stage Failure Ledger
3. Exact `path/to/file.ext :: symbolName` anchors
4. Failing command/error logs, root cause, or triggering `git diff` excerpt
5. Concrete fix sequence or `.patch` specification

## 4. Preference Routing & Master Harness Sync Commands
*(See also `skills/pref-consolidator/SKILL.md`.)*
- **On-Demand Sync (Never Run Watchers/Daemons):**
  - Sync all 7 harnesses (`SymbolicLink -> HardLink -> copy`), all 5 skill junction roots, and GitHub:
    `powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.agent-templates\sync-all.ps1"` (or `run-sync.bat`)
  - Extract live preferences into `SECTION8_REVIEW.md`:
    `powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.agent-templates\sync-all.ps1" -Extract` (or `run-extract.bat`)
- **Semantic Scope Routing:**
  - **Project-Specific:** Local `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`.
  - **Universal:** Append to master `AGENTS.md` Live User Preferences as `- [PREF: Descriptive-Slug | YYYY-MM-DD | Category] Plain-English rule.`, then run `sync-all.ps1`.
  - **Ambiguous / Borderline:** Record in `./AGENTS.md` first, then ask in 1 line: *"Recorded in project AGENTS.md. Promote to global master AGENTS.md?"*
