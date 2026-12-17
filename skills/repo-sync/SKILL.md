---
name: repo-sync
description: >-
  Use automatically after editing user-facing behavior, APIs/CLIs, architecture, traps, docs/,
  contracts/, or initiatives/ (Fast Mode via docs_update.py), on session start when a root
  TEMP_SYNC_*.md inbox note exists (Inbox Mode), or when asked to "update the docs" / "check repo
  sync" or before bumping/pushing a milestone vX.Y.Z tag (Full Mode via check_sync.py). Runs
  pinpoint doc-impact, anchor validation, TEMP_*.md fold/delete, doc-graph & RAG Manager sync,
  git-drift sweeps, and template-parity refreshes of already-scaffolded repos (missing scaffolding:
  use repo-bootstrap). Do NOT use for conversational
  preference/decision harvesting or Global AGENTS.md harness sync (use context-harvester) or
  Obsidian vault note cleanup (use markdown-organizer).
---

# Unified Code-to-Docs Sync, Impact & Template Parity (`repo-sync`)

Single Code/Git-driven engine keeping canonical `docs/`, `./AGENTS.md`, `file :: symbol` anchors, `TEMP_*.md` / `TEMP_SYNC_*.md` notes, `doc-graph.json`, `RAG Manager`, and Agents Framework templates synchronized across three speeds.

## Mode Selection (Run at the Exact Lifecycle Stage)

| Mode | When to Run | Primary Tool |
| :--- | :--- | :--- |
| **1. Inbox Mode** | **Before starting** if root `TEMP_SYNC_*.md` exists | [references/sync-protocols.md](references/sync-protocols.md) |
| **2. Fast Mode** | **After every non-trivial code/doc/contract edit** (or after `context-harvester` edits repo docs) | `scripts/docs_update.py` (`--phase pre` / `--phase post --wake`) |
| **3. Full Mode** | **At milestones / `vX.Y.Z` tags** or explicit *"update/sync docs"* / *"upgrade framework"* | `scripts/check_sync.py --json --fetch-github` + `ops-kit` |

---

## 1. Inbox Mode (Before Editing — `TEMP_SYNC_*.md`)
Whenever a root `TEMP_SYNC_*.md` cross-repo notice exists, read it immediately, present provenance and proposed updates to the user, fold accepted durable facts into canonical `docs/` and `./AGENTS.md`, verify lossless, and delete `TEMP_SYNC_*.md` (see [references/sync-protocols.md](references/sync-protocols.md)).

## 2. Fast Mode (After Every Non-Trivial Edit — `docs_update.py`)
*(Resolve `scripts/docs_update.py` relative to this `SKILL.md` if `%USERPROFILE%\.agent-framework` is absent.)*

1. **Pre-Commit / Post-Edit Impact Check (`--phase pre`):**
   ```powershell
   python "%USERPROFILE%\.agent-framework\skills\repo-sync\scripts\docs_update.py" --repo . --phase pre --json
   ```
   - Jump directly to each `doc_id :: heading (L#)` in `affected_locations` and update stale `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DECISIONS_AND_TRAPS.md`, `contracts/`, or `./AGENTS.md` (skip doc churn on pure internal refactors/typos).
   - If `ephemeral_files` lists `TEMP_*.md` or `HANDOVER.md`, fold durable facts into canonical `docs/`, verify lossless, and delete them before staging.
   - If a contract edit affects sibling repos or doc intent is ambiguous, confirm via `skills/interactive-gate/SKILL.md`.
2. **Validate, Rebuild Doc Graph & Sync to `RAG Manager` (`--phase post --wake`):**
   ```powershell
   python "%USERPROFILE%\.agent-framework\skills\repo-sync\scripts\docs_update.py" --repo . --phase post --wake --json
   ```
   - Runs `scripts/validate-repo.py` (UTF-8 no-BOM, JSON validity, disposable-file block, `file :: symbol` anchors) if present, rebuilds `%LOCALAPPDATA%\ServerManager\doc-graph.json`, and incrementally syncs changed docs/contracts into `RAG Manager` (`--wake` starts offline services temporarily and stops them cleanly).
3. **Git Hooks & Auto-Wake Toggle:** Global hooks (`pre-commit`, `post-commit`, `post-merge`) live in `~/.git-hooks` (`doc_graph.py hooks install|status`); toggle commit-time RAG auto-wake with `doc-rag-toggle on|off|status`.

## 3. Full Mode (Milestones, Releases & Template Parity — `check_sync.py`)
1. **Run Deterministic Sync Check First:**
   ```powershell
   python "%USERPROFILE%\.agent-framework\skills\repo-sync\scripts\check_sync.py" --json --fetch-github
   ```
2. **Reconcile All 5 Pillars:**
   - **Git Drift (Code vs. Docs):** Inspect `git log --stat <last_doc_commit>..HEAD` (or since last `v*` tag); auto-update stale `PRODUCT.md` (`Verified By:`), `DECISIONS_AND_TRAPS.md`, `ARCHITECTURE.md`, `RUNBOOK.md`, `README.md`, `./AGENTS.md`, and `THIRD_PARTY_NOTICES.md`. Only touch `docs/diagrams/` if explicitly requested.
   - **Interconnectedness Repair:** Fix `broken_anchors`, `missing_scripts`, missing core docs, or `ops_kit_advisory` (run `skills/ops-kit/SKILL.md` on workable milestones/`vX.Y.Z`); register changed ports/CLIs via `skills/ecosystem/SKILL.md`.
   - **Agents Framework Parity Upgrade:** Auto-copy unmodified `scripts/validate-repo.py` & `scripts/report-ci-failure.py` from `templates/`; migrate legacy `[TYPE: Slug]` boilerplate to plain Markdown + `file :: symbol` anchors and `kebab-case` `docs/modules/`; merge missing structure into custom `./AGENTS.md`, `ci.yml`, `local-ci.ps1` while preserving repo-specific commands/traps. If core scaffolding is missing entirely, hand off to `skills/repo-bootstrap/SKILL.md`.
   - **Guardrail:** If an upgrade would overwrite heavy custom CI, delete existing files, or resolve ambiguous architectural intent, pause and confirm via `skills/interactive-gate/SKILL.md`.
   - **Cross-Repo Contracts & `TEMP_*.md` Cleanup:** Follow [references/sync-protocols.md](references/sync-protocols.md) and finish with Fast Mode `--phase post --wake`.

## Ownership Boundary
- **Owns:** Code-to-doc and doc-to-doc sync (Fast/Full/Inbox Modes), `doc_graph.py`, RAG doc sync, and writing untracked `TEMP_SYNC_<source-repo>.md` inbox notes into sibling repos.
- **Delegates:** Contract/initiative/port/registry drift validation belongs to `ecosystem` (`ecosystem_doctor.py --contract`); GitNexus/Serena indexing belongs to `code-intel`.
