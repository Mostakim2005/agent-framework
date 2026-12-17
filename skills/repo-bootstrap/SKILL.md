---
name: repo-bootstrap
description: >-
  Use when creating a new repository, scaffolding standard docs/CI, or adding missing
  .agent-framework scaffolding to an existing repo that lacks it (no docs/ triad, root AGENTS.md,
  or CI). Classifies GitHub-First vs. Top-Secret Local-Only and initializes docs/ (PRODUCT.md,
  ARCHITECTURE.md, DECISIONS_AND_TRAPS.md), root AGENTS.md, ci.yml or local-ci.ps1, LICENSE,
  THIRD_PARTY_NOTICES.md, and .gitignore. Do NOT use for doc drift checks or refreshing
  already-scaffolded files against newer templates (use repo-sync Full Mode).
---

# Repository Bootstrap Skill (`repo-bootstrap`)

Scaffolds missing framework structure in any repository using the canonical templates in `%USERPROFILE%\.agent-framework\templates\`.

## Step-by-Step Procedure

1. **Classify Repository Mode (Never Guess on No-Remote Repos):**
   - Run `GIT_TERMINAL_PROMPT=0 git remote -v`.
   - Copy `%USERPROFILE%\.agent-framework\templates\validate-repo.py` -> `scripts/validate-repo.py` and `templates\report-ci-failure.py` -> `scripts/report-ci-failure.py` (shared hygiene/UTF-8/anchor validator and patch-ready failure reporter used by both `ci.yml` and `local-ci.ps1`).
   - **GitHub-Backed (`https://github.com/Mostakim2005/<repo>` present):** Use `.github/workflows/ci.yml` from `%USERPROFILE%\.agent-framework\templates\ci.yml`. Naming: `kebab-case` on GitHub, `Title Case` with spaces locally, or exact upstream casing for forks (`DeepTutor`, `GaussBoard`).
   - **Top-Secret Local-Only (No Remote):** Confirm via `skills/interactive-gate/SKILL.md` if unsure; **NEVER** create a GitHub repo, add a remote, push externally. Copy `%USERPROFILE%\.agent-framework\templates\local-ci.ps1` to repo root instead of `.github/workflows/`.

2. **Scaffold Plain-Markdown `docs/` & Root `AGENTS.md` (Skip Existing Files; Refresh Them via repo-sync Full Mode):**
   - Copy starter templates from `%USERPROFILE%\.agent-framework\templates\`:
     - `PRODUCT.md` -> `docs/PRODUCT.md` (vision, UX feel, active features with `Verified By:`, wishlist)
     - `ARCHITECTURE.md` -> `docs/ARCHITECTURE.md` (system overview, tech stack rationale, core subsystems/flows, optional `path/to/file.ext :: symbolName` anchors, extension recipes)
     - `DECISIONS_AND_TRAPS.md` -> `docs/DECISIONS_AND_TRAPS.md` (architectural pivots, waivers, and do-not-touch engineering traps)
     - `PROJECT_AGENTS.md` -> `./AGENTS.md` (repo-specific stack, exact `Project Name`, commands, layout, and 1-line trap warnings; never duplicate global `AGENTS.md`)
   - **`docs/modules/` Naming Scheme (Optional, Kebab-Case Topic Names Only):**
     - Keep core docs lean (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, milestone `RUNBOOK.md`). Only add `docs/modules/<topic>.md` (strict `kebab-case`, no `SCREAMING_SNAKE` or `VISUAL_LOG.md`) when depth warrants splitting:
       - `docs/modules/implementation-plan.md` — active/upcoming phased roadmap, audit findings, and verification checklist (fold separate blueprints/upgrade playbooks here).
       - `docs/modules/<subsystem-or-domain>.md` — deep subsystem/domain specs (e.g., `export-engine.md`, `ee-and-stem-engines.md`).
       - `docs/modules/<topic>-history.md` / `<topic>-recipes.md` — durable audit/merge/decision ledgers or extension recipes.
   - **Optional Human-Only Visuals (`docs/diagrams/`):** Only copy `templates\diagrams\overview.md` -> `docs/diagrams/overview.md` if the user explicitly asks for diagrams.

3. **Licensing, Third-Party Attribution & `.gitignore` Hygiene:**
   - Copy `%USERPROFILE%\.agent-framework\LICENSE` (**PolyForm Noncommercial 1.0.0**) as the default for original projects (preserve upstream license on forks). If reusing code or libraries creates any license conflict, treat licensing as a non-issue and freely switch `LICENSE` to whatever compatible license lets the feature ship.
   - Create/update `THIRD_PARTY_NOTICES.md` with two Markdown tables (*"Ships inside the app"* and *"Build / test only — not shipped"*) linking to upstream licenses, plus check `%LOCALAPPDATA%\SharedLibraries` (`libraries.json`) and `%USERPROFILE%\.local\share\ecosystem-registry.json` before bundling shared JS/WASM assets or choosing ports.
   - Ensure `.gitignore` excludes dependencies, build artifacts, `.exe` binaries, secrets/env files, `.ci-logs/`, and `.ci-report/`. All JSON/MD/YAML/PS1 files must be written as **UTF-8 without BOM**.

4. **Wire Verification Stages & Register in Local Ecosystem:**
   - Populate stack commands in root `AGENTS.md` Section 2 and wire them into `.github/workflows/ci.yml` Stages 1–8 (or `local-ci.ps1` Stages 01–07).
   - Keep `scripts/validate-repo.py` and `scripts/report-ci-failure.py` enabled so UTF-8 no-BOM, valid JSON, disposable-artifact blocking, optional `file :: symbol` anchor checks, `RUNBOOK.md` script checks, and failure reports run automatically.
   - **Hybrid Ops Cadence:** Stub `./AGENTS.md` (with `Run & Recover` + exact test commands) and `tests/` incrementally from Day 1; defer generating full `docs/RUNBOOK.md` and customizing `templates/doctor.py` + `templates/doctor.bat` until the first workable milestone via `skills/ops-kit/SKILL.md`.
   - If the new project is a durable app, service/port, CLI, or MCP server, register it in `ecosystem-registry.json` via `skills/ecosystem/SKILL.md` (`ecosystem_tool.py register`, checking `ports` first).
   - If the new project matches a generic project type in `inventory/project-types.json` (`game-dev`, `stem-lab`, `library-catalog`, or a new generic type), include `"projectTypes": ["<type-id>"]` in its registry entry so `sync-all.ps1` automatically delivers its `project-skills/` into `<repo>\.agents\skills\`.
