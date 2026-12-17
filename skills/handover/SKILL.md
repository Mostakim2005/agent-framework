---
name: handover
description: >-
  Use when pausing mid-task, switching models/agents, running low on token quota, or handing off
  work to a weaker model (AA Index 30-35). Generates a disposable <=40-line HANDOVER.md snapshot
  with exact git state, next steps, file :: symbol anchors, and active gotchas. Do NOT maintain
  HANDOVER.md on completed tasks (delete when done).
---

# Mid-Task Handover & Weak-Model Fallback Skill (`handover`)

Creates a tight, disposable snapshot so a fresh chat, a different agent harness, or a weaker/low-quota model (AA Index 30–35) can pick up work cold in 1 turn without re-reading the entire repo.

## Rules
- **Disposable Only:** Never maintain `HANDOVER.md` on completed, cleanly pushed tasks. Overwrite it when handing off mid-task, and delete it (or keep it gitignored) once the task finishes. Before deleting a completed `HANDOVER.md`, run `skills/context-harvester/SKILL.md` if the session produced durable decisions, traps, or preferences.
- **Hard Budget (<=40 lines):** Keep the entire handover concise enough to cost <600 tokens so low-quota and smaller-context models can act on it immediately.
- **Concrete > Abstract:** Always include exact file paths, `file :: symbol` anchors, and copy-pasteable commands. If next-step priorities or target fallback scope are ambiguous, clarify via `skills/interactive-gate/SKILL.md` before writing `HANDOVER.md`.

## Procedure

1. **Capture Live State:**
   - Run `GIT_TERMINAL_PROMPT=0 git status --short` and `git rev-parse --short HEAD` + current branch.
   - Note any failing test/command output (1–3 lines max).

2. **Write `HANDOVER.md` (or Output as a Copy-Paste Prompt Block):**
   ```markdown
   # Task Handover (Disposable — Delete When Done)
   * **Repo / Branch / Commit:** `<repo>` | `<branch>` | `<sha>`
   * **Goal:** [1 sentence: exact outcome we are trying to reach]
   * **Status:** [Done so far vs. what is currently incomplete or failing]

   ## Changed / Active Files
   * `path/to/file.ext :: symbolName` — [1-line note on what changed or needs editing]

   ## Exact Next Steps (Do in Order)
   1. [Concrete action + exact file/symbol]
   2. [Exact verification command, e.g., `doctor.bat --json` or `npm test`]

   ## Active Gotchas (Do Not Repeat)
   * [Max 3 short bullets of session-specific traps or failed attempts]

   ## Weak-Model / Low-Quota Fallback Mode
   * Skip heavy audits (`code-audit`, `uiux-audit`) and broad repo exploration.
   * Use `./AGENTS.md` (**Run & Recover**) and `docs/RUNBOOK.md` (`doctor.bat`) to operate or verify the app.
   * Execute only the scoped steps above; defer new features or large refactors until a stronger model is available.
   ```

3. **Remind About Git Hygiene:**
   - Do not commit `HANDOVER.md` to permanent history unless the user explicitly asks to share mid-task state across machines.
