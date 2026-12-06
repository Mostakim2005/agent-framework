# repo-sync — Reference Details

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
1. **Find Pinpoint Impact:** After non-trivial code edits, run `python "%USERPROFILE%\.agent-framework\skills\repo-sync\scripts\doc_graph.py" impact --git-diff .` (or `impact <repo:doc_path>` / `impact "@contract::Section"` after doc or contract edits).
2. **Pinpoint Update:** Jump directly to the reported `doc_id :: heading (L#)` lines to update only the affected sections and `file :: symbol` anchors without reading whole docs.
3. **Verify & Refresh Graph (Automatic):** Run `python scripts/validate-repo.py` (if present), re-run `check_sync.py`, and automatically refresh `doc_graph.py index` + `doc_graph.py sync-rag --wake` whenever docs, contracts, or initiatives changed (stops temporary services afterward).
4. Summarize what docs, anchors, and templates were updated and why.
