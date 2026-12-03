---
name: git-patch-apply
description: >-
  Safely extract, validate, apply, and verify numbered Git patch archives (such as
  gemini-patches.zip produced from Repomix XML reviews) with safety checkpoints,
  escalating git apply fallback tiers, manual .rej hunk resolution, sanity audits,
  and build/test verification. Use when the user asks to apply git patches, apply a
  patch zip/archive, apply gemini-patches.zip, or apply patches from a frontier model
  or Repomix handoff.
---

# Safe Git Patch Applier

Extract, validate, safely apply, and verify numbered Git `.patch` files from a `.zip` archive (e.g., `gemini-patches.zip`) or folder, using strict safety checkpoints and escalating fallback tiers.

## Workflow

### Step 1 — Safety Checkpoint

Run `git status` in the target repository before touching any files:

```powershell
git status
```

- If uncommitted changes exist, **stop and warn the user**. Offer to:
  1. Stash current changes (`git stash push -u -m "pre-patch-backup"`), or
  2. Create a temporary branch (e.g., `git checkout -b patch/gemini-apply`) so rollback is instant.
- Wait for the user's choice before proceeding if the working tree is dirty.

### Step 2 — Extract & Read `HANDOFF.md`

Extract the `.zip` archive into a temporary directory outside tracked files (such as `.git/tmp-patches`):

```powershell
$patchDir = ".git/tmp-patches"
if (Test-Path $patchDir) { Remove-Item -LiteralPath $patchDir -Recurse -Force }
New-Item -ItemType Directory -Path $patchDir -Force | Out-Null
Expand-Archive -LiteralPath "<path-to-gemini-patches.zip>" -DestinationPath $patchDir -Force
```

- Read `HANDOFF.md` inside `$patchDir` **first** to confirm:
  - Exact patch apply order
  - Expected touched file paths
  - Verification commands (build, lint, typecheck, tests)

### Step 3 — Apply Sequentially with Escalating Fallbacks

Process each numbered `.patch` file in strict dependency order (`01-*.patch`, `02-*.patch`, etc.) using three escalating tiers:

1. **Tier A (Strict):**
   ```powershell
   git apply --check "$patchDir/<FILE>.patch"
   ```
   If clean, apply directly:
   ```powershell
   git apply "$patchDir/<FILE>.patch"
   ```

2. **Tier B (Relaxed):**
   If Tier A fails, retry dry-run and apply with relaxed hunk/whitespace/EOF flags to handle miscounted hunk headers, spacing differences, or EOF mismatches:
   ```powershell
   git apply --recount --ignore-whitespace --inaccurate-eof --check "$patchDir/<FILE>.patch"
   git apply --recount --ignore-whitespace --inaccurate-eof "$patchDir/<FILE>.patch"
   ```

3. **Tier C (Partial & Manual):**
   If hunks still fail, apply what succeeds and emit `.rej` files for the rest:
   ```powershell
   git apply --recount --ignore-whitespace --reject "$patchDir/<FILE>.patch"
   ```
   - Locate and read every generated `*.rej` file.
   - Manually apply each rejected hunk to the matching source context.
   - Delete all `*.rej` files before moving on to the next `.patch` file.

### Step 4 — Sanity Audit

After all patches are applied, inspect the working tree:

```powershell
git status
git diff --stat
```

Confirm all of the following:
- Zero leftover `*.rej` files anywhere in the repository (`Get-ChildItem -Recurse -Filter *.rej`).
- No stray extracted `.patch` or `HANDOFF.md` files in the tracked working tree.
- No accidental line-number prefixes (e.g., `+42: const x = 1;`) entered the codebase from the Repomix XML snapshot.

### Step 5 — Verify Build & Tests

Run the verification commands listed in `HANDOFF.md` (or the repository's standard build, lint, typecheck, or test scripts). Report any failures immediately with the exact failing command and error output.

### Step 6 — Cleanup & Report (No Auto-Commit)

1. Remove the temporary extraction directory:
   ```powershell
   Remove-Item -LiteralPath ".git/tmp-patches" -Recurse -Force -ErrorAction SilentlyContinue
   ```
2. Report a concise summary to the user:
   - Applied patches and which tier (A / B / C) each used
   - Any manually resolved `.rej` hunks (file and brief description)
   - Verification / build / test results
3. **Never auto-commit or push** unless the user explicitly asks you to.
