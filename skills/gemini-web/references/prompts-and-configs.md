# Gemini Web Prompts & Skeleton+Cluster Config (`gemini-web`)

Use one of the two prompt templates below when handing off a Repomix snapshot to Gemini Web, plus the optional temporary `repomix.config.json` recipe for large repositories.

---

## Prompt A — Direct Patch Generation (`gemini-patches.zip`)

Use when the active cluster is uncompressed (`--output-show-line-numbers`) and Gemini Web should produce directly applicable Git unified diffs.

```markdown
You are acting as a senior architect reviewing the attached Repomix Markdown codebase snapshot.

### Pre-Flight Integrity Check
1. Before generating patches, list the **first** and **last** file paths in `# Directory Structure` to confirm zero attachment truncation.
2. If any files are Tree-sitter compressed (`--compress`), treat them strictly as **read-only orientation**—never emit diff hunks against compressed files.

### Strict Patch Generation Rules
1. **Strip Line-Number Prefixes:** Use snapshot line numbers ONLY to calculate accurate hunk headers—NEVER include line-number prefixes inside the diff body.
2. **Valid Git Unified Diff Format:** Standard `git diff` headers (`--- a/...`, `+++ b/...`; `/dev/null` for new/deleted files).
3. **Accurate Hunks & Context:** Exact `@@ -oldStart,oldCount +newStart,newCount @@` headers with >=3 context lines, matching indentation, LF (`\n`), trailing newline.
4. **Atomic, Ordered Patches:** Split unrelated changes into numbered `.patch` files (`01-core.patch`, `02-ui.patch`) in strict dependency order.
5. **Deliverable Format:** Package all `.patch` files plus `HANDOFF.md` (apply order, touched files, verification commands) into `gemini-patches.zip`. No truncated code or placeholders.

### Task
[Describe the bug fix, refactor, or feature here]
```

---

## Prompt B — Planner → Executor Handoff Spec (Plan Mode)

Use when architecture/contracts are unsettled, changes span 5+ coupled files, compressed repo context is included, or a weaker/low-quota local model (AA Index 30–35) will execute the edits.

```markdown
You are acting strictly as the **Planner** reviewing the attached Repomix snapshot. Do NOT output code dumps or zip patches; output a crisp Markdown execution spec for a local coding agent to execute deterministically.

### Pre-Flight Integrity Check
Before planning, list the **first** and **last** file paths in `# Directory Structure` to confirm zero attachment truncation.

### Required Execution Spec Sections
1. **Scope & Non-Goals:** Exact list of files the executor *may* edit vs. files that are **off-limits**.
2. **Interface / Type Contracts:** Exact function signatures, types, schemas, and payloads defined upfront so the executor does not guess.
3. **Atomic, Ordered Steps:** Sequential steps (1 file or 1 logical unit per step) referencing exact file paths and line numbers from the snapshot.
4. **Edge Cases & Gotchas:** Null/empty handling, error paths, concurrency/ordering invariants, and version-specific API constraints.
5. **Verification Loop:** Exact lint, typecheck, build, and test commands to run after edits, plus expected pass criteria.

### Goal
[Describe the feature, refactor, or root-cause bug investigation here]
```

---

## Option C — Large-Repo Skeleton + Cluster (`--config`)

For repositories too large for full export even with `--include`, combine **Tree-sitter compressed signatures** for the rest of the repo with **full uncompressed source** for the active vertical slice.

> **Repo Hygiene:** Write this file to `$env:TEMP\repomix-cluster.json` (never inside the repo) and delete it after running Repomix.
> **Diff Rule:** Compressed files lose original line numbers. Pair Option C with **Prompt B (Plan Mode)**, or restrict **Prompt A** patches strictly to the uncompressed cluster files.

```json
{
  "output": {
    "style": "markdown",
    "parsableStyle": true,
    "showLineNumbers": true,
    "truncateBase64": true,
    "compress": true,
    "patterns": [
      {
        "pattern": "AGENTS.md"
      },
      {
        "pattern": "package.json"
      },
      {
        "pattern": "src/types/**"
      },
      {
        "pattern": "src/auth/**"
      },
      {
        "pattern": "tests/auth/**"
      },
      {
        "pattern": "dist/**",
        "directoryStructureOnly": true
      }
    ]
  }
}
```

*How `output.patterns` works:* Repomix evaluates patterns top-to-bottom (**first matching glob wins**). Entries with no `compress` flag force **full uncompressed content** (overriding global `"compress": true`); `directoryStructureOnly: true` keeps paths in the tree while omitting file contents.

```powershell
npx --yes repomix@latest --config "$env:TEMP\repomix-cluster.json" -o "$env:USERPROFILE\Downloads\Repo-cluster.txt" --ignore "*.lock,package-lock.json,pnpm-lock.yaml,yarn.lock,bun.lockb,Cargo.lock,poetry.lock,Pipfile.lock,composer.lock,Gemfile.lock,*.min.js,*.min.mjs,*.min.css,*.map,*.png,*.jpg,*.jpeg,*.gif,*.webp,*.ico,*.svg,*.pdf,*.zip,*.tar,*.gz,*.7z,*.exe,*.dll,*.so,*.dylib,*.wasm,*.bin,*-cluster.txt,*-codebase.txt"
```
If the output exceeds `350 KB` (`358,400` bytes), delete it and re-run with `--split-output 350kb`.
