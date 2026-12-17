---
name: context-harvester
description: >-
  Use at the end of a feature or milestone, before /compact, when closing HANDOVER.md, or on
  "harvest context", "consolidate learnings", "remember <X>", or Section 8 preference sync to
  distill durable preferences, product non-goals, decisions, rejected-approach tombstones, and
  reusable workflows from a chat session, route each item to its single canonical home (linter/test,
  repo docs, skills, or Global AGENTS.md), and sync Global AGENTS.md across all 6 harnesses via
  sync-all.ps1 / run-sync.bat / run-extract.bat. Do NOT use for code-diff doc/anchor/RAG sync or
  template upgrades (use repo-sync), mid-task working snapshots (use handover), or Obsidian vault
  cleanup (use markdown-organizer).
---

# Context Harvester & Preference Consolidation (`context-harvester`)

Distills durable human intent, preferences, uncommitted dead-end tombstones, and repeatable workflows from chat sessions into their single canonical home—and owns Global `AGENTS.md` Section 8 extraction and 6-harness sync.

## Core Invariants
1. **One-Fact-One-Layer:** Never duplicate a rule across two files; place each item per the Placement Rubric in `skills/framework-authoring/SKILL.md` and leave only a one-line pointer elsewhere.
2. **Evidence Before Belief:** Verify architectural and code claims against live files/diffs before writing them to docs.
3. **Tombstone Failures:** Record rejected approaches and failed checks in `docs/DECISIONS_AND_TRAPS.md` (`Rejected / Waived`) so future sessions never re-propose dead ends.
4. **No Silent Global or Skill Edits:** Always present a Diff-First Proposal via `skills/interactive-gate/SKILL.md` before modifying Global `AGENTS.md`, creating/patching skills, or promoting `[Inferred]` items.
5. **Freshness Boundary:** For code-vs-docs drift or stale-anchor audits, delegate to `skills/repo-sync/SKILL.md` (`check_sync.py`) and `skills/code-audit/SKILL.md` (`skills/code-audit/references/AUDITS.md` Modules 6 & 13)—never duplicate them here.

## The 4-Gate Capture Filter (Run Before Routing Anything)

| Gate | Check | Outcome if Failed |
| :--- | :--- | :--- |
| **1. Ephemerality** | One-off debug scratch, temp workaround, or already obvious from reading source code? | **Discard.** |
| **2. Recurrence & Blast-Radius** | Would a fresh chat tomorrow repeat a mistake, break an assumption, or violate style without this? | **Discard.** |
| **3. Cheapest Enforcement** | Can a linter, formatter, type rule, schema, or unit test enforce this deterministically? | **Route to code/tooling**, not Markdown. |
| **4. Provenance & Trust** | Directly stated/confirmed (`[Explicit]`) or guessed from edits/tone (`[Inferred]`)? | Tag `[Explicit]`/`[Inferred]`; require user approval via `skills/interactive-gate/SKILL.md` before promoting `[Inferred]`. |

## Modes

### Mode 1: Session Harvest (Default — End of Feature / Milestone / Pre-`/compact` / Closing `HANDOVER.md`)
1. **Harvest Session Trace (Read-Only):** Scan conversation corrections, design pivots, uncommitted failed attempts, architectural changes, and repeatable workflows. Ignore raw tool-output spam.
2. **Run 4-Gate Triage:** Drop ephemeral items; route deterministic checks to linters/tests; tag survivors with Durability (`permanent` / `project-lifetime` / `until-refactor`) and Provenance (`[Explicit]` / `[Inferred]`).
3. **Route & Deduplicate:** Load [references/routing-matrix.md](references/routing-matrix.md). Map each item to exactly one canonical file; read the target file (and check existing skills) first to prevent duplicates.
4. **Reconcile Conflicts & Placement:** Mark replaced decisions `Status: Superseded by <Title>` in `docs/DECISIONS_AND_TRAPS.md` (never silently delete history); add `Rejected / Waived` tombstones; keep deep details out of Global/Project `AGENTS.md` per the Placement Rubric, delegating to `docs/modules/` or skills.
5. **Diff-First Approval & Post-Write Chain:** Present the Consolidation Proposal table via `skills/interactive-gate/SKILL.md`. After confirmation, apply approved edits and chain cleanly:
   - Project `docs/` or `./AGENTS.md` edited -> run `skills/repo-sync/SKILL.md` Fast Mode (`docs_update.py --repo . --phase post --wake`).
   - Skill created or patched -> verify via `skills/framework-authoring/SKILL.md` (`sync_skill_index.py`, `ci_validate.py`, `unittest`).
   - Global `AGENTS.md` edited -> sync harnesses via Mode 3 below.

### Mode 2: Quick Capture (`remember <X>`)
Skip full session scanning. Run the 4-Gate Filter on `<X>`, inspect the single canonical target from [references/routing-matrix.md](references/routing-matrix.md), and propose one exact diff via `skills/interactive-gate/SKILL.md`.

### Mode 3: Harness Sync & Section 8 Extraction (Global `AGENTS.md`)
1. **Extract & Inspect:** Run `powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.agent-framework\sync-all.ps1" -Extract` and read `%USERPROFILE%\.agent-framework\SECTION8_REVIEW.md` to check link health across all 6 harnesses and review `- [PREF: Slug | YYYY-MM-DD | Category]` entries.
2. **Route by Scope:** Move project-specific rules to the repo's `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`. Merge universal cross-project rules concisely into Global `AGENTS.md` Steps 1–7 (confirming conflicts/ambiguities via `skills/interactive-gate/SKILL.md`).
3. **Clean & Sync:** Remove folded `- [PREF: ...]` lines from `## Live User Preferences` (UTF-8 no-BOM), run `powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.agent-framework\sync-all.ps1"` (or `-NoGitPush` for local-only sync), and verify CI (`gh run list` / `gh run watch`) when pushing.
