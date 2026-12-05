---
name: repo-sync
description: >-
  Use when asked to "update the docs" / "check repo sync", before bumping/pushing a milestone
  vX.Y.Z tag, when a root TEMP_SYNC_*.md cross-repo inbox note exists, or when folding and
  deleting TEMP_*.md files. Runs check_sync.py to detect code-vs-docs drift, verify file :: symbol
  anchors and script refs, sync .agent-templates helpers, and reconcile cross-repo notes. Do NOT
  use for Obsidian vault note cleanup (use markdown-organizer).
---

# Repository Sync, Doc Staleness & Template Parity Skill (`repo-sync`)

Runs a fast, deterministic Python stdlib check against git history, cross-file links, and `%USERPROFILE%\.agent-templates\templates\` so documentation, scripts, and CI never silently drift behind code.

## When to Trigger
1. **Explicit Request:** User asks to *"update the docs"*, *"sync docs"*, *"check if the repo is stale"*, or *"upgrade to latest agent-templates"*.
2. **Major / Milestone Release Gate:** Automatically before creating or pushing a major/milestone `vX.Y.Z` release tag—pairing with `skills/ops-kit/SKILL.md` to generate/refresh `docs/RUNBOOK.md`, `scripts/doctor.py`, and package repeatable repo-specific tasks into dedicated repo scripts (`scripts/`) or repo-local skills (`.agents/skills/<task>/SKILL.md`). *(Routine commit drift between releases is advisory only; keep `docs/DECISIONS_AND_TRAPS.md` traps and `validate-repo.py` anchors updated incrementally.)*

## Execution Procedure (Auto-Fix Docs & Scripts; Ask Only When Destructive/Ambiguous)

### 1. Run the Deterministic Sync Check First (Saves Context)
Run `check_sync.py` from this skill folder (passing `--fetch-github` if `%USERPROFILE%\.agent-templates` is not present locally):
```powershell
python "%USERPROFILE%\.agent-templates\skills\repo-sync\scripts\check_sync.py" --json --fetch-github
```
*(In non-Windows environments or when running from the synced skill directory, resolve `scripts/check_sync.py` relative to this `SKILL.md`.)*

### 2. Inspect & Reconcile All 5 Pillars
1. **Git Drift (Code vs. Docs):**
   - Inspect `git log --stat <last_doc_commit>..HEAD` (or since the last `v*` tag) for changed files in `src/`, entrypoints, manifests (`package.json`, `pyproject.toml`), CLI flags, or workflows.
   - Read `docs/PRODUCT.md`, `docs/DECISIONS_AND_TRAPS.md`, `docs/ARCHITECTURE.md`, optional `docs/RUNBOOK.md`, `README.md`, and `./AGENTS.md` directly.
   - **Auto-update** stale sections so they match live code (new/changed features, `Verified By:` tests, architecture flows, `file :: symbol` anchors, `RUNBOOK.md` CLI commands, and `THIRD_PARTY_NOTICES.md`).
   - Only update `docs/diagrams/` if the user explicitly requested diagram updates (never force diagram churn).
2. **Interconnectedness Repair:**
   - Fix any `broken_anchors` (`file :: symbol` pointing to renamed or moved functions), `missing_scripts` (`./AGENTS.md` or `docs/RUNBOOK.md` referencing nonexistent `.bat`/`.ps1`/`scripts/*.py`/`npm run`/`uv run` commands), or missing core docs (`PRODUCT.md`, `DECISIONS_AND_TRAPS.md`, `ARCHITECTURE.md`).
   - If `ops_kit_advisory` flags missing `docs/RUNBOOK.md` or `scripts/doctor.py` on a workable milestone or `vX.Y.Z` tag, run `skills/ops-kit/SKILL.md` to generate/update them.
   - If the repo's port, CLI, MCP endpoint, or shared library changed (or a durable app isn't registered yet), sync its entry via `skills/ecosystem/SKILL.md` (`ecosystem_tool.py register`).
3. **`.agent-templates` Parity Upgrade:**
   - **Unmodified CI Helpers (`scripts/validate-repo.py`, `scripts/report-ci-failure.py`):** Auto-copy the latest canonical versions from `%USERPROFILE%\.agent-templates\templates\` (or `https://raw.githubusercontent.com/Mostakim2005/agent-templates/main/templates/`).
   - **Legacy Syntax Migration:** Automatically replace deprecated `[TYPE: Slug] | Aliases:` / `> **1-Line Summary:**` / `Links:` boilerplate in `docs/` with clean plain-Markdown headings + optional `file :: symbol` anchors, and migrate `docs/DIAGRAMS.md` -> `docs/diagrams/overview.md` if present.
   - **Custom/Repo-Specific Files (`./AGENTS.md`, `ci.yml`, `local-ci.ps1`):** Merge missing structural pieces (such as Section 1 `Run & Recover` in `./AGENTS.md` or the non-blocking tag/staleness check in CI) **while preserving all repo-specific stack commands, trap warnings, and custom steps**.
   - **Rename-Prep (Agents Framework):** Prefer "Agents Framework" in new/updated prose while preserving `%USERPROFILE%\.agent-templates` paths until final folder/repo cutover.
   - **Guardrail:** If a template upgrade would overwrite heavy custom CI logic, delete existing files, or resolve an ambiguous architectural intent (e.g., whether a changed behavior was intentional or a bug), **pause and ask via `skills/interactive-gate/SKILL.md` (`ask_question`) before changing it**.
4. **Cross-Repo Sync & `TEMP_SYNC_<source-repo>.md` Inbox:**
   - **Sending a Sync Note (From Source Repo):** When a breaking, API/CLI, schema, or contract change affects a sibling repo listed in `./AGENTS.md` (`Integrates With:`) or `ecosystem-registry.json`:
     1. Update the Single Source of Truth (`PC Manager/contracts/` / `ecosystem-registry.json`) first, and update `%USERPROFILE%\Documents\Agentic Harness\PC Manager\initiatives\<slug>.md` if the change is part of a tracked multi-repo initiative.
     2. Create or append to an **untracked** root `TEMP_SYNC_<source-repo>.md` in the affected peer repo using this provenance header:
        ```markdown
        # Cross-Repo Sync Notice (Temporary — Fold & Delete After Review)
        - **Source Repo:** `<source-repo>`
        - **Agent / Model:** `<agent-or-model>`
        - **Timestamp (UTC):** `<YYYY-MM-DDTHH:MM:SSZ>`
        - **Source Commit:** `<short-sha>`
        - **Feature / Change:** <1-2 line summary of what changed>
        - **Affected Docs / Action Needed:** <which docs/code in this repo need review or update>
        ```
     3. Never silently commit or push the sibling repo. If the sibling repo is missing locally, report the ready-to-apply sync note in your final reply.
   - **Receiving & Reconciling (On Session Start in Peer Repo):** Whenever a root `TEMP_SYNC_*.md` exists, read it immediately, present the provenance and proposed updates to the user for final analysis, fold accepted durable facts into canonical `docs/` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `RUNBOOK.md`, `./AGENTS.md`), verify nothing durable was lost or left stale, and delete `TEMP_SYNC_*.md`.
5. **Temporary vs. Durable Doc Cleanup (`TEMP_*.md` Fold-Verify-Delete):**
   - **Durable Docs (Keep & Maintain):** Non-`TEMP_` files in `docs/` (`PRODUCT.md`, `ARCHITECTURE.md`, `DECISIONS_AND_TRAPS.md`, `RUNBOOK.md`, `ECOSYSTEM_GUIDE.md`, reusable weak-model playbooks).
   - **Temporary Docs (Ephemeral):** `TEMP_PLAN_*.md`, `TEMP_SYNC_*.md`, `TEMP_AUDIT_*.md`, `TEMP_NOTES_*.md`, and `HANDOVER.md`.
   - **Cleanup Workflow:** Read each `TEMP_*.md` -> incorporate any durable facts into canonical `docs/` -> verify nothing durable was dropped or left stale -> delete the temporary file (`validate-repo.py` blocks committing `TEMP_*.md` and `HANDOVER.md`).
   - **Guardrail:** Never auto-delete pre-existing non-`TEMP_` `.md` files without asking the user first.

### 3. Post-Change Doc-Impact Loop & Verification
1. **Find Pinpoint Impact:** After non-trivial code edits, run `python "%USERPROFILE%\.agent-templates\skills\repo-sync\scripts\doc_graph.py" impact --git-diff .` (or `impact <repo:doc_path>` / `impact "@contract::Section"` after doc or contract edits).
2. **Pinpoint Update:** Jump directly to the reported `doc_id :: heading (L#)` lines to update only the affected sections and `file :: symbol` anchors without reading whole docs.
3. **Verify & Refresh Graph:** Run `python scripts/validate-repo.py` (if present), re-run `check_sync.py`, and refresh `doc_graph.py index` (plus `doc_graph.py sync-rag` when `RAG Manager` is running).
4. Summarize what docs, anchors, and templates were updated and why.
