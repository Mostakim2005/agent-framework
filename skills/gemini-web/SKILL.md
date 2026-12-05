---
name: gemini-web
description: >-
  Use for two-way Gemini Web / frontier-model handoffs: (1) pack a Git repo, directory, remote
  GitHub repo, or archive (.zip/.tar.gz) into an AI-ready Repomix XML snapshot (codebase.xml)
  with line numbers and a strict Git patch-generation prompt, or (2) safely extract, validate,
  apply, and verify numbered Git patch archives (gemini-patches.zip) with dirty-tree checkpoints,
  Tier A/B/C fallback application, manual .rej resolution, and build/test verification. Do NOT use for calling the Gemini API directly (use gemini-api-dev/gemini-api-cli) or routine local git commits.
---

# Gemini Web Frontier Handoff (`gemini-web`)

Two-way workflow bridging local agentic execution with frontier web models (such as Gemini Web): export clean, line-numbered codebases via Repomix XML, then safely apply and verify returned numbered Git patch archives (`gemini-patches.zip`).

---

## Mode 1: Pack & Export (`codebase.xml` via Repomix)

Bundle a local Git repository, remote GitHub repo, or Git archive into a clean, upload-ready XML file (`codebase.xml`) without lockfiles, binaries, build outputs, or ignored clutter.

### Prerequisites Check
Verify `npx` is available (`Get-Command npx -ErrorAction Stop`). If missing, stop and ask the user to install Node.js.

### 1. Local Git Repository / Project Directory
```powershell
npx --yes repomix@latest --style xml --parsable-style --output-show-line-numbers -o codebase.xml --ignore "*.lock,package-lock.json,pnpm-lock.yaml,yarn.lock,bun.lockb,Cargo.lock,poetry.lock,Pipfile.lock,composer.lock,Gemfile.lock,*.png,*.jpg,*.jpeg,*.gif,*.webp,*.ico,*.svg,*.pdf,*.zip,*.tar,*.gz,*.7z,*.exe,*.dll,*.so,*.dylib,*.wasm,*.bin,codebase.xml"
```
- `--output-show-line-numbers` prefixes lines (e.g., `42: const x = 1;`) so frontier models compute exact unified-diff hunk headers.
- **Repo hygiene:** Write to `%USERPROFILE%\Downloads\<Repo-Title-Case>-codebase.xml` if the repo should stay clean for `git status`.

### 2. Remote Git Repository
```powershell
npx --yes repomix@latest --remote <owner/repo-or-https-url> --style xml --parsable-style --output-show-line-numbers -o "<output-path>\codebase.xml"
```
Add `--remote-branch <branch-tag-or-sha>` when targeting a specific branch, tag, or commit.

### 3. Git Archive (`.zip`, `.tar`, `.tar.gz`, `.tgz`)
Extract to a temp directory under `$env:TEMP`, run Repomix against it, output to `%USERPROFILE%\Downloads\<ArchiveName>-codebase.xml`, then delete the temp directory.

### 4. Handling Large Repositories
- Inspect token culprits: `--token-count-tree 500 --top-files-len 20`, then exclude non-essential folders with `-i "docs/**,tests/**,fixtures/**"`.
- Compress structure via Tree-sitter: `--compress` (or trim comments/blanks with `--remove-comments --remove-empty-lines`).
- Split for multi-file upload: `--split-output 2mb`.

### 5. Verification & Frontier Patch-Generation Prompt
Confirm the `.xml` file exists and is non-empty, report path/file count/token count, and include this copy-ready prompt:

```markdown
You are acting as a senior architect reviewing the attached Repomix XML codebase snapshot.

### Strict Patch Generation Rules
1. **Strip Line-Number Prefixes:** Use XML line numbers ONLY to calculate accurate hunk headers—NEVER include line-number prefixes inside the diff body.
2. **Valid Git Unified Diff Format:** Standard `git diff` headers (`--- a/...`, `+++ b/...`; `/dev/null` for new/deleted files).
3. **Accurate Hunks & Context:** Exact `@@ -oldStart,oldCount +newStart,newCount @@` headers with >=3 context lines, matching indentation, LF (`\n`), trailing newline.
4. **Atomic, Ordered Patches:** Split unrelated changes into numbered `.patch` files (`01-core.patch`, `02-ui.patch`) in strict dependency order.
5. **Deliverable Format:** Package all `.patch` files plus `HANDOFF.md` (apply order, touched files, verification commands) into `gemini-patches.zip`. No truncated code or placeholders.

### Task
[Describe the bug fix, refactor, or feature here]
```

---

## Mode 2: Safe Git Patch Applier (`gemini-patches.zip`)

### Step 1 — Safety Checkpoint
Run `git status` first. If uncommitted changes exist, **stop, warn the user, and offer `git stash push -u -m "pre-patch-backup"` vs. a temporary branch (`git checkout -b patch/gemini-apply`) via `skills/interactive-gate/SKILL.md` (`ask_question` with `is_multi_select: true`)**.

### Step 2 — Extract & Read `HANDOFF.md`
Extract outside tracked files (`.git/tmp-patches`):
```powershell
$patchDir = ".git/tmp-patches"
if (Test-Path $patchDir) { Remove-Item -LiteralPath $patchDir -Recurse -Force }
New-Item -ItemType Directory -Path $patchDir -Force | Out-Null
Expand-Archive -LiteralPath "<path-to-gemini-patches.zip>" -DestinationPath $patchDir -Force
```
Read `HANDOFF.md` first for patch apply order, expected touched files, and verification commands.

### Step 3 — Apply Sequentially with Escalating Fallbacks
Process numbered `.patch` files in strict order using 3 tiers:
1. **Tier A (Strict):** `git apply --check "$patchDir/<FILE>.patch"` -> `git apply "$patchDir/<FILE>.patch"`
2. **Tier B (Relaxed):** `git apply --recount --ignore-whitespace --inaccurate-eof --check "$patchDir/<FILE>.patch"` -> apply with same flags.
3. **Tier C (Partial & Manual):** `git apply --recount --ignore-whitespace --reject "$patchDir/<FILE>.patch"` -> read every `*.rej`, manually apply rejected hunks, and delete all `*.rej` before the next patch.

### Step 4 — Sanity Audit, Verify & Cleanup
1. Check `git status` and `git diff --stat`: confirm zero `*.rej`, zero stray `.patch`/`HANDOFF.md` in tracked files, and zero accidental line-number prefixes (`+42: ...`).
2. Run verification commands from `HANDOFF.md` (build/lint/typecheck/tests).
3. Remove `.git/tmp-patches`, report applied patches (with tier A/B/C), any manual `.rej` fixes, and verification results. **Never auto-commit or push** unless the user asks.
