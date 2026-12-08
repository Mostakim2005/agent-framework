---
name: gemini-web
description: >-
  Use for two-way Gemini Web / frontier-model handoffs: (1) scout a vertical-slice cluster or
  pack a local repo, remote GitHub repo, or archive (.zip/.tar.gz) into an AI-ready Repomix
  Markdown (.txt) snapshot with line numbers and a Planner or Patch-Generation prompt, or (2) safely extract,
  validate, apply, and verify numbered Git patch archives (gemini-patches.zip) with dirty-tree
  checkpoints, Tier A/B/C fallback application, manual .rej resolution, and build/test checks.
  Do NOT use for calling the Gemini API directly (use gemini-api-dev/gemini-api-cli) or routine local git commits.
---

# Gemini Web Frontier Handoff (`gemini-web`)

Two-way bridge between local agentic execution and frontier web models (e.g. Gemini Web): pack line-numbered vertical-slice clusters or full snapshots via Repomix, then either execute a Planner spec or safely apply returned numbered Git patch archives (`gemini-patches.zip`).

---

## Mode 1: Pack & Export (via Repomix)

Verify `npx` (`Get-Command npx -ErrorAction Stop`). If missing, stop and ask the user to install Node.js.

> **350 KB Per-File Hard Cap:** Every uploaded file must be **`<= 350 KB` (`358,400` bytes)**—Gemini Web truncates attachments around ~392 KB, dropping files at the bottom. Never use `--split-output 1mb` or `2mb`; if over `350 KB`, delete and re-run with `--split-output 350kb`.
> **Format Default (Markdown as `.txt`):** Default to `--style markdown --parsable-style` saved as `.txt` (`<Repo>-cluster.txt` / `<Repo>-codebase.txt`)—avoids `.xml` upload rejections and XML entity escaping (`&lt;`/`&gt;`) while keeping code verbatim inside dynamic backtick fences.

### Shared Clean Flags
Use `--truncate-base64`, `--output-show-line-numbers`, and ignore lockfiles, binaries, minified bundles, and source maps. Write outputs to `%USERPROFILE%\Downloads\` unless repo-root output is requested:
```powershell
$repomixCommon = @(
  "--style", "markdown", "--parsable-style", "--output-show-line-numbers", "--truncate-base64",
  "--ignore", "*.lock,package-lock.json,pnpm-lock.yaml,yarn.lock,bun.lockb,Cargo.lock,poetry.lock,Pipfile.lock,composer.lock,Gemfile.lock,*.min.js,*.min.mjs,*.min.css,*.map,**/dist/**,**/build/**,*.png,*.jpg,*.jpeg,*.gif,*.webp,*.ico,*.svg,*.pdf,*.zip,*.tar,*.gz,*.7z,*.exe,*.dll,*.so,*.dylib,*.wasm,*.bin,codebase.txt,*-cluster.txt,*-codebase.txt"
)
```

### 1A. Vertical-Slice Cluster (Recommended for Medium/Large Repos)
Scout 5–15 tightly coupled files instead of splitting an entire repo: (1) entry point (UI/command/route/handler), (2) 1–2 hops of core logic/services, (3) shared types/schemas/manifests (`package.json`, `pyproject.toml`, `go.mod`), and (4) relevant tests + `./AGENTS.md`. Pick the packing method that fits the task (clarify via `skills/interactive-gate/SKILL.md` if scope is ambiguous):
- **Agent Scout (`--stdin`, best precision):** Trace imports or GitNexus `query`/`context`/`impact`, write exact paths to `$env:TEMP\cluster-files.txt`, and include the full repo tree:
  ```powershell
  Get-Content "$env:TEMP\cluster-files.txt" | npx --yes repomix@latest --stdin --include-full-directory-structure @repomixCommon -o "$env:USERPROFILE\Downloads\Repo-cluster.txt"
  ```
- **Direct Globs (`--include`):** Use `--include` (never `-i`, which is `--ignore`):
  ```powershell
  npx --yes repomix@latest --include "AGENTS.md,package.json,src/types/**,src/auth/**,tests/auth/**" --include-full-directory-structure @repomixCommon -o "$env:USERPROFILE\Downloads\Repo-cluster.txt"
  ```
- **Skeleton + Cluster (`--config`, very large repos):** Tree-sitter `--compress` repo + uncompressed cluster whitelist via `$env:TEMP\repomix-cluster.json` — see [prompts-and-configs.md](references/prompts-and-configs.md).
- **WIP Debug / Audit Loop:** Append `--include-diffs` to include uncommitted working-tree and staged changes.

### 1B. Full Local Repo, Remote Repo, or Archive
- **Local Repo:** `npx --yes repomix@latest @repomixCommon -o "$env:USERPROFILE\Downloads\Repo-codebase.txt"`
- **Remote GitHub Repo:** `npx --yes repomix@latest --remote <owner/repo-or-https-url> @repomixCommon -o "$env:USERPROFILE\Downloads\Repo-codebase.txt"` (add `--remote-branch <ref>` if needed).
- **Archive (`.zip`, `.tar`, `.tar.gz`, `.tgz`):** Extract under `$env:TEMP`, run Repomix there, output to `Downloads\`, then delete the temp dir.
- **Large Repo Triage:** Audit token culprits with `--token-count-tree 500 --top-files-len 20`, trim via `--ignore` or scope via `--include "src/**"`, and use `--compress` or `--remove-comments --remove-empty-lines` only when exact line diffs are not needed.

### 1C. Verify & Hand Off Prompt
Confirm output file(s) exist, are non-empty, and every part is `<= 350 KB`. Report paths, sizes, file count, token count, and copy the matching prompt from [prompts-and-configs.md](references/prompts-and-configs.md):
- **Prompt A (`gemini-patches.zip`):** Direct `.patch` files for localized, uncompressed changes.
- **Prompt B (Planner Spec):** 5-section Markdown spec for multi-file contracts, compressed Skeleton+Cluster snapshots, or weak-model execution.

---

## Mode 2: Safe Git Patch Applier (`gemini-patches.zip`)

### Step 1 — Safety Checkpoint
Run `git status` first. If uncommitted changes exist, **stop, warn the user, and offer `git stash push -u -m "pre-patch-backup"` vs. a temporary branch (`git checkout -b patch/gemini-apply`) via `skills/interactive-gate/SKILL.md`**.

### Step 2 — Extract & Read `HANDOFF.md`
```powershell
$patchDir = ".git/tmp-patches"
if (Test-Path $patchDir) { Remove-Item -LiteralPath $patchDir -Recurse -Force }
New-Item -ItemType Directory -Path $patchDir -Force | Out-Null
Expand-Archive -LiteralPath "<path-to-gemini-patches.zip>" -DestinationPath $patchDir -Force
```
Read `HANDOFF.md` first for patch apply order, touched files, and verification commands.

### Step 3 — Apply Sequentially with Escalating Fallbacks
Process numbered `.patch` files in strict order:
1. **Tier A (Strict):** `git apply --check "$patchDir/<FILE>.patch"` -> `git apply "$patchDir/<FILE>.patch"`
2. **Tier B (Relaxed):** `git apply --recount --ignore-whitespace --inaccurate-eof --check "$patchDir/<FILE>.patch"` -> apply with same flags.
3. **Tier C (Partial & Manual):** `git apply --recount --ignore-whitespace --reject "$patchDir/<FILE>.patch"` -> inspect every `*.rej`, apply rejected hunks manually, and delete all `*.rej` before the next patch.

### Step 4 — Sanity Audit, Verify & Cleanup
1. Run `git status` and `git diff --stat`: confirm zero `*.rej`, zero stray `.patch`/`HANDOFF.md` in tracked files, and zero accidental line-number prefixes (`+42: ...`).
2. Run verification commands from `HANDOFF.md` (build/lint/typecheck/tests).
3. Delete `.git/tmp-patches`, report applied patches (tier A/B/C), manual `.rej` fixes, and verification results. **Never auto-commit or push** unless asked.
