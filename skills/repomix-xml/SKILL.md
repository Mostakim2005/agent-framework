---
name: repomix-xml
description: >-
  Pack a Git repository, local project directory, remote GitHub repo, or Git archive
  (.zip/.tar.gz) into a clean, AI-ready XML file (codebase.xml) with line numbers using Repomix,
  respecting .gitignore and excluding lockfiles, binaries, and secrets for upload to
  frontier chat models, and provide a strict Git patch-generation prompt. Use when the user asks to
  pack a repo to XML, run repomix, export a codebase for another AI/frontier model, or bundle a Git
  repository or archive.
---

# Repomix Codebase XML Packer

Bundle a local Git repository, remote GitHub repo, or Git archive into a clean, upload-ready XML file (`codebase.xml`) without lockfiles, binaries, build outputs, or ignored clutter.

## Prerequisites Check

Verify `npx` is available before running:

```powershell
Get-Command npx -ErrorAction Stop
```

If `npx` is missing, stop and ask the user to install Node.js (which provides `npx`).

## Core Workflows

### 1. Local Git Repository / Project Directory

Run from the repository root (or pass the target directory path):

```powershell
npx --yes repomix@latest --style xml --parsable-style --output-show-line-numbers -o codebase.xml --ignore "*.lock,package-lock.json,pnpm-lock.yaml,yarn.lock,bun.lockb,Cargo.lock,poetry.lock,Pipfile.lock,composer.lock,Gemfile.lock,*.png,*.jpg,*.jpeg,*.gif,*.webp,*.ico,*.svg,*.pdf,*.zip,*.tar,*.gz,*.7z,*.exe,*.dll,*.so,*.dylib,*.wasm,*.bin,codebase.xml"
```

Notes:
- `--output-show-line-numbers` prefixes every line with its line number (e.g., `42: const x = 1;`) so frontier models can compute exact unified-diff hunk headers.
- Repomix respects `.gitignore`, `.ignore`, and its built-in default ignore list (`node_modules`, `.git`, build folders, etc.) automatically, and runs Secretlint checks by default.
- Adding the explicit `--ignore` list guarantees lockfiles, binary assets, and any previous `codebase.xml` are excluded.
- **Repo hygiene:** If the user wants `codebase.xml` outside the working tree (or if the repo has no `.gitignore` rule for `codebase.xml` and should stay clean for `git status`), write directly to `%USERPROFILE%\Downloads\<Repo-Title-Case>-codebase.xml` or confirm whether to keep `codebase.xml` in the repo root.

### 2. Remote Git Repository

```powershell
npx --yes repomix@latest --remote <owner/repo-or-https-url> --style xml --parsable-style --output-show-line-numbers -o "<output-path>\codebase.xml"
```

Add `--remote-branch <branch-tag-or-sha>` when targeting a specific branch, tag, or commit.

### 3. Git Archive (`.zip`, `.tar`, `.tar.gz`, `.tgz`)

When given an exported archive file instead of a working tree:

1. Extract to a clean temporary directory under `$env:TEMP`:
   ```powershell
   $tmpDir = Join-Path $env:TEMP ("repomix-archive-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
   New-Item -ItemType Directory -Path $tmpDir -Force | Out-Null
   # For .zip:
   Expand-Archive -LiteralPath "<archive-path>" -DestinationPath $tmpDir -Force
   # For .tar / .tar.gz / .tgz:
   # tar -xf "<archive-path>" -C $tmpDir
   ```
2. Run Repomix against `$tmpDir`, outputting `codebase.xml` to the requested destination (or `%USERPROFILE%\Downloads\<ArchiveName>-codebase.xml`):
   ```powershell
   npx --yes repomix@latest "$tmpDir" --style xml --parsable-style --output-show-line-numbers -o "<output-path>\codebase.xml" --ignore "*.lock,package-lock.json,pnpm-lock.yaml,yarn.lock,bun.lockb,Cargo.lock,poetry.lock,*.png,*.jpg,*.jpeg,*.gif,*.webp,*.ico,*.pdf,*.zip,*.tar,*.gz,*.exe,*.dll,*.wasm,*.bin"
   ```
3. Clean up the temporary extracted directory:
   ```powershell
   Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
   ```

## Handling Large Repositories (Token / Size Limits)

If `repomix` output shows the token count or file size is too large for the target chat interface:
- **Inspect biggest culprits first:** add `--token-count-tree 500 --top-files-len 20` to see which files/directories consume tokens, then exclude non-essential folders with `-i "docs/**,tests/**,fixtures/**"`.
- **Structural compression:** add `--compress` (uses Tree-sitter to keep signatures/classes/interfaces while trimming bodies).
- **Trim whitespace/comments:** add `--remove-comments --remove-empty-lines`.
- **Split for multi-file upload:** add `--split-output 2mb` (produces `codebase.1.xml`, `codebase.2.xml`, etc.).

## Verification

After running Repomix:
1. Confirm the output `.xml` file exists and is non-empty (`Get-Item <output-path>`).
2. Report the output file path, total files packed, total tokens/chars reported by Repomix, and any files flagged or skipped (e.g., security check warnings).
3. Include the copy-ready **Frontier Model Patch-Generation Prompt** below when the user plans to upload `codebase.xml` to a frontier model for code changes.

## Frontier Model Patch-Generation Prompt

Provide this template alongside `codebase.xml` so the receiving frontier model produces clean, directly applicable Git patches:

```markdown
You are acting as a senior architect reviewing the attached Repomix XML codebase snapshot.

### Strict Patch Generation Rules
1. **Strip Line-Number Prefixes:** The XML file prefixes each line with a line number (for example, `42: const x = 1;`). Use those numbers ONLY to calculate accurate hunk headers—NEVER include the line-number prefixes inside the diff body.
2. **Valid Git Unified Diff Format:** Every change must use standard `git diff` headers:
   - Modified file: `diff --git a/path/to/file b/path/to/file`, `--- a/path/to/file`, `+++ b/path/to/file`
   - New file: `--- /dev/null`, `+++ b/path/to/newfile`
   - Deleted file: `--- a/path/to/oldfile`, `+++ /dev/null`
3. **Accurate Hunks & Context:** Include exact `@@ -oldStart,oldCount +newStart,newCount @@` hunk headers with at least 3 unchanged context lines before and after every change. Match original indentation (tabs vs. spaces) and end every file with a trailing newline using LF (`\n`) line endings.
4. **Atomic, Ordered Patches:** Split unrelated changes into numbered patch files (`01-core.patch`, `02-ui.patch`, etc.) in strict dependency order so each applies cleanly on top of the previous one.
5. **Deliverable Format:** Package all `.patch` files plus a brief `HANDOFF.md` (listing apply order, exact file paths touched, and verification commands) into a single downloadable `.zip` file named `gemini-patches.zip`. Do not truncate code or use placeholders like `// ... existing code ...`.

### Task
[Describe the bug fix, refactor, or feature you want here]
```
