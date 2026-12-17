---
name: code-intel
description: >-
  Single owner of GitNexus knowledge-graph and Serena MCP symbol-level code intelligence across all
  code repositories: index boot/staleness checks, query/context/impact/detect_changes usage, Serena
  project activation, .git/info/exclude hygiene, and automatic post-commit re-indexing. Do NOT use
  on `.agent-framework` itself (never index `.agent-framework` in GitNexus or Serena) or for
  non-code/documentation-only folders.
---

# Code Intelligence (`code-intel`)

Owns **GitNexus** (execution flows, callers, blast-radius impact, change detection) and **Serena MCP** (symbol-level navigation and refactors) across all code repositories.

## 1. Boot & Indexing Rules
- **Automatic Boot Check:** `scripts/checkpoint.py boot` runs automatically via `SessionStart` hook where supported (otherwise run `py -3 %USERPROFILE%\.agent-framework\scripts\checkpoint.py boot`).
- **Never Index `.agent-framework`:** Skip GitNexus and Serena on `.agent-framework` itself.
- **Exclude Hygiene:** Always keep `.gitnexus/` and `.serena/` in `<gitdir>/info/exclude` (never commit tool caches).
- **Stale or Missing Index:** If `.gitnexus/` is missing or behind `HEAD`, `checkpoint.py boot` spawns a detached `gitnexus analyze <repo>` in the background. If `.serena/project.yml` is missing, call Serena `activate_project`.

## 2. During Coding (GitNexus + Serena)
- **GitNexus MCP:**
  - Check `list_repos` to confirm the active repo is indexed.
  - Use `query` (execution flows), `context` (360-degree callers/callees), and `impact` (blast radius) **before** editing shared or public symbols.
  - Treat `risk: UNKNOWN` as unresolved and verify callers manually before refactoring.
- **Serena MCP:**
  - Run `initial_instructions` -> `activate_project` -> `serena_repl` (with `s.info(...)`) for symbol-level navigation and targeted edits.

## 3. Verification & Post-Commit Refresh
- **Before Claiming Done:** Run `scripts/checkpoint.py finish` (auto via `Stop` hook where supported) and GitNexus `detect_changes` on indexed repos.
- **Automatic Post-Commit Re-Index:** The global `~/.git-hooks/post-commit` hook (installed by `doc_graph.py hooks install`) automatically spawns detached `gitnexus analyze` and `doc_graph.py hook-sync` after every commit.
