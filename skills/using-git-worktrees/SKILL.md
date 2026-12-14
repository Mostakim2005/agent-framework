---
name: using-git-worktrees
description: >-
  Use when starting feature work or parallel refactors that need filesystem/branch isolation from the
  current working tree. Checks native harness workspace isolation first, then falls back to git
  worktree with .gitignore safety and a clean test baseline. Do NOT use for routine single-branch
  edits or final branch cleanup (use repo-sync / docs-update).
---

# Using Git Worktrees (`using-git-worktrees`)

Isolates parallel or risky feature work cleanly without polluting the main working tree.

## 1. Check Native Isolation First
- If the active harness provides native branch/workspace isolation for subagents or swarm workers, prefer that over manual `git worktree` commands.
- Use manual `git worktree` when working directly on a feature branch that needs its own checkout directory.

## 2. Safe Worktree Setup Protocol
1. **Pick location:** Prefer an existing repo-configured directory (`.worktrees/` or `worktrees/`) if present; otherwise place outside the repo (e.g. sibling `../<repo>-wt-<branch>`) so nested files are never scanned accidentally.
2. **Verify `.gitignore`:** If placing `.worktrees/` inside a repo, confirm `git check-ignore -q .worktrees` succeeds before creating it so worktree files are never committed.
3. **Create worktree:** `git worktree add <path> -b <feature-branch>` (or attach an existing branch).
4. **Project setup & baseline check:** Install minimal required deps if needed, run the project's test suite (`npm test` / `pytest` / `validate-repo.py`), and confirm a clean baseline before editing. If baseline tests already fail, report them immediately instead of masking them.
5. **Cleanup after merge:** `git worktree remove <path>` and `git branch -d <branch>` once merged and verified.
