---
name: pref-consolidator
description: >-
  Use when the user asks to extract Section 8 preferences, review or consolidate - [PREF: ...]
  rules into global AGENTS.md Sections 1-7, or sync AGENTS.md and skills across all 6 harnesses
  and GitHub via sync-all.ps1 / run-sync.bat / run-extract.bat. Do NOT use for project-specific
  repo rules (put those in ./AGENTS.md or docs/DECISIONS_AND_TRAPS.md) or mid-task session handoffs
  (use handover).
---

# Section 8 Preference Extraction & Consolidation Skill (`pref-consolidator`)

Manages cross-harness preference rescue, deduplication, consolidation into master `%USERPROFILE%\.agent-framework\AGENTS.md`, and symlink synchronization.

## Step-by-Step Procedure

1. **Extract & Inspect Current Harness State:**
   - Run the non-interactive extractor:
     `powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.agent-framework\sync-all.ps1" -Extract`
   - Read `%USERPROFILE%\.agent-framework\SECTION8_REVIEW.md` (gitignored) to inspect link health across all 6 harnesses (`Antigravity`, `DeepSeekHarness`, `OpenCode`, `CommandCode`, `Codex`, `Freebuff`) and review every unique `- [PREF: Slug | YYYY-MM-DD | Category]` entry.

2. **Route by Semantic Scope:**
   - **Project-Specific Rules** (coupled to one repo's stack, ports, layout, or domain traps) -> belong in that repo's root `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`, never in master `AGENTS.md`.
   - **Universal Cross-Project Preferences** -> fold concisely into the matching section (`Sections 1–7`) of `%USERPROFILE%\.agent-framework\AGENTS.md` (if any Section 8 rule is ambiguous or conflicts with existing rules, confirm via `skills/interactive-gate/SKILL.md` using `ask_question` with `is_multi_select: true`):
     - Merge into existing bullets instead of appending duplicate prose so per-turn token weight stays lean.
     - Preserve all existing non-conflicting rules verbatim in meaning.

3. **Clean Section 8 & Update Consolidation Date:**
   - Remove the folded `- [PREF: ...]` bullets from Section 8 of `%USERPROFILE%\.agent-framework\AGENTS.md` and update the `*(All preferences up to YYYY-MM-DD have been consolidated...)*` marker (UTF-8 without BOM).

4. **Sync All Harnesses, Skills & GitHub + Verify CI:**
   - Run the master sync script (keeping `.ps1` edits 7-bit ASCII if modified):
     `powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.agent-framework\sync-all.ps1" -CommitMessage "docs(agents): consolidate Section 8 preferences into master AGENTS.md"`
   - Watch the triggered `Mostakim2005/agent-framework` GitHub Actions run (`gh run list` / `gh run watch`) to confirm structure, UTF-8 no-BOM, skill frontmatter, and `PSScriptAnalyzer` checks pass.
