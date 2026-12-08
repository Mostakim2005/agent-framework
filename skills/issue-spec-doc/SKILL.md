---
name: issue-spec-doc
description: >-
  Use when the user reports bugs, feature requests, or UI/UX improvements and wants you to
  investigate, match each item against the codebase (and live device/browser evidence when
  applicable), and write a detailed, implementation-ready Markdown specification/handoff document
  with exact file paths, `file :: symbol` anchors, root causes, proposed solutions, and
  verification criteria without editing application code. Do NOT use when the user wants you to
  implement fixes directly, run a full 14-module security/code audit (use `code-audit`), or
  generate a mid-task session snapshot (use `handover`).
---

# Issue-to-Codebase Specification Writer (`issue-spec-doc`)

Turns user feedback (bugs, feature ideas, UI/UX critiques, live screenshots) into a crisp, implementation-ready Markdown specification so another developer or agent can execute every fix accurately without re-investigating.

## 1. Core Contract (Investigate & Document — Do Not Edit App Code)
- **Read-Only on App Code:** Never modify application source files during an `issue-spec-doc` pass unless the user explicitly switches to implementation mode.
- **Evidence First:** Every documented item MUST be verified against actual source files (and live device/browser captures when available). Never guess symbol names, line numbers, or root causes.
- **Iterative Accumulation:** Users often share feedback across multiple turns. Append or update items in the same spec document rather than scattering separate files.

## 2. Investigation Workflow
1. **Capture Live Evidence (When Applicable):**
   - For Android apps on a connected phone, use `android-wireless` (`adb_wireless.py capture`, `adb shell wm size/density`, `logcat`) or `android-cli` (`android layout`, `android screen capture`).
   - For web/Electron apps, use `chrome-devtools` or browser screenshots.
   - Record viewport metrics (e.g. `1080×2400 @ 480 dpi -> 360×800 dp`) and observable failure states.
2. **Trace to Exact Code Anchors (No Line Numbers):**
   - Locate the responsible files, classes, functions/composables, and callers using GitNexus (`query`/`context`), Serena, or targeted search.
   - **Never include brittle line numbers** — line numbers go stale on the first edit. Always use durable symbol anchors: `` `path/to/file.ext :: SymbolName` `` or `` `path/to/file.ext :: ClassName.methodName` `` (optionally naming a unique local variable or branch identifier for large functions, e.g., `(`quickSeekStripRef`)`).
   - Check `docs/DECISIONS_AND_TRAPS.md` so proposed solutions never violate known repo invariants.
3. **Pair with UI/UX Craft (When UI Is Involved):**
   - Check modal sizing, typography hierarchy, touch targets, portrait vs. landscape adaptation, and title truncation (reference `uiux-audit` craft sheets when relevant).

## 3. Ephemeral Naming & Standard Document Structure
Because fix/feature specs are temporary handoff documents that get folded into canonical `docs/` and deleted once implemented, they **MUST** follow the Agents Framework `TEMP_*` convention:
- **Repo-local handoff (Default):** Save at repo root as `TEMP_PLAN_<TOPIC>.md` (or `TEMP_AUDIT_<TOPIC>.md` for pure bug/UI audits). This guarantees `git status` / `validate-repo.py` / `repo-sync` treat it as ephemeral, never commit it, and prompt to fold durable facts into canonical `docs/` and delete it once done.
- **Disposable external handoff:** Save to `%USERPROFILE%\Downloads\<repo>-fix-spec.md` when the user wants it outside the repo.

For each numbered item, include:
1. **Title & Severity / Type** (`High` / `Medium` / `Low` — Bug, Feature, or UI/UX)
2. **Symptoms & Live Evidence** (what the user sees + screenshot/logcat/metrics findings)
3. **Code Anchors** (exact repo-relative paths + `` `file :: symbol` `` anchors — **no line numbers**)
4. **Root Cause** (exact execution path explaining *why* it happens)
5. **Proposed Solution** (concrete, minimal, step-by-step code changes — including portrait/landscape behavior for UI)
6. **Verification Plan** (unit tests, UI checks, or device verification steps)

## 4. Handoff Rules
- Keep each section scannable and free of filler prose.
- Explicitly note if a secondary bug or cleanup opportunity (e.g. orphaned temp files, truncated headers) was discovered during investigation.
- Confirm to the user where the spec was saved and summarize the tracked items so they can add more feedback or hand it off.
