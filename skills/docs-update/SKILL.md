---
name: docs-update
description: >-
  Use automatically after editing user-facing behavior, APIs/CLIs, architecture, traps, docs/,
  contracts/, or initiatives/, or before committing/pushing non-trivial changes, to run the
  incremental doc-impact check, anchor validation, doc-graph index refresh, and RAG Manager sync
  pipeline (docs_update.py). Do NOT use for full milestone vX.Y.Z RUNBOOK/template upgrades (use
  repo-sync / ops-kit) or Obsidian vault deduplication (use markdown-organizer).
---

# Incremental Docs Update, Impact & RAG Sync (`docs-update`)

Automates the continuous **Two-Speed Docs** loop (`AGENTS.md` Section 6.1) in one deterministic wrapper (`scripts/docs_update.py`) so code/contract edits never leave stale docs, broken anchors, or an out-of-date `RAG Manager` index.

## Scope Boundary (`docs-update` vs. `repo-sync`)

- **`docs-update` (Every Non-Trivial Change):** Pinpoint `doc_graph.py impact` -> update affected `docs/` & `./AGENTS.md` -> fold/delete `TEMP_*.md` -> `validate-repo.py` -> rebuild `doc-graph.json` -> `sync-rag --wake`.
- **`repo-sync` (Milestones, Releases, Template Upgrades):** Full `check_sync.py` template parity, `scripts/validate-repo.py` upgrades, legacy syntax migration, and cross-repo `TEMP_SYNC_*.md` sweeps.

## Execution Workflow

*(Resolve `scripts/docs_update.py` relative to this `SKILL.md` if `%USERPROFILE%\.agent-framework` is absent.)*

### 1. Pre-Commit / Post-Edit Impact Check (`--phase pre`)
Run immediately after code, CLI, or contract edits (pass `--base <sha>` if inspecting an already-committed range):
```powershell
python "%USERPROFILE%\.agent-framework\skills\docs-update\scripts\docs_update.py" --repo . --phase pre --json
```
- Jump directly to each reported `doc_id :: heading (L#)` in `affected_locations` and update stale `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DECISIONS_AND_TRAPS.md`, `contracts/`, or `./AGENTS.md` (skip doc churn for pure internal refactors/typos).
- If `ephemeral_files` lists any `TEMP_*.md` or `HANDOVER.md`, fold durable facts into canonical `docs/`, verify lossless, and delete them before staging.
- If a contract edit affects sibling repos or doc intent is ambiguous, confirm via `skills/interactive-gate/SKILL.md` (`ask_question` with `is_multi_select: true`).

### 2. Validate, Rebuild Doc Graph & Sync to `RAG Manager` (`--phase post --wake`)
Run after doc/contract edits (or right before/after commit+push):
```powershell
python "%USERPROFILE%\.agent-framework\skills\docs-update\scripts\docs_update.py" --repo . --phase post --wake --json
```
- Runs the repo's `scripts/validate-repo.py` (UTF-8 no-BOM, JSON validity, disposable-file block, and `file :: symbol` anchor verification) if present.
- Rebuilds `%LOCALAPPDATA%\ServerManager\doc-graph.json` across all registered ecosystem and Agentic Harness repos.
- Incrementally syncs changed `docs/`, `contracts/`, `initiatives/`, and `AGENTS.md` into `RAG Manager` (`--wake` starts offline `RAG Manager`/`Ollama` temporarily and stops them cleanly afterward; `--auto-wake` respects `doc-graph-config.json`).

### 3. Automatic Git Hooks & RAG Wake Toggle
- Global git hooks (`pre-commit` validation + detached `post-commit`/`post-merge` `doc_graph.py hook-sync`) live in `~/.git-hooks` (`doc_graph.py hooks install|status`).
- Toggle commit-time RAG Manager auto-wake anytime with `doc-rag-toggle on|off|status` (or `doc_graph.py rag-toggle on|off|status`).
