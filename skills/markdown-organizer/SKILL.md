---
name: markdown-organizer
description: >-
  Lossless organization, deduplication, syntax repair, and structural enhancement of messy,
  multi-paste, or multi-version Markdown and Obsidian notes. Uses a Python stdlib audit script
  (scripts/md_audit.py) to detect duplicates and broken syntax pre-edit, manage temporary .bak
  backups on large files, verify zero dropped URLs/IDs/prices/wikilinks/entities post-edit
  (blocking .bak deletion until checks pass), and report before/after token estimates. Defers
  code-anchored repo docs/ to repo-sync. Trigger when asked to organize, deduplicate, merge,
  clean up, repair, or estimate tokens for Markdown or Obsidian files.
---

# Markdown Organizer, Deduplicator & Lossless Audit (`markdown-organizer`)

Turns sprawling, multi-paste, or multi-version Markdown notes (AI chat dumps, Obsidian vault notes, reference catalogs) into clean, single-source-of-truth Markdown **without dropping a single unique URL, ID, price, wikilink, or nuance**.

## Scope & Guardrails

1. **In-Repo Docs Guardrail (`repo-sync` Boundary):**
   - Do **NOT** use this skill to audit code-vs-docs staleness or template parity on `docs/PRODUCT.md`, `docs/DECISIONS_AND_TRAPS.md`, `docs/ARCHITECTURE.md`, or `./AGENTS.md`—use `skills/repo-sync/SKILL.md` for that.
   - Only clean/deduplicate an in-repo `.md` file when explicitly asked, and preserve all `` `path/to/file.ext :: symbolName` `` anchors, `Verified By:` lines, and plain-Markdown headings intact.
2. **Obsidian Vault Safety:**
   - Preserve YAML frontmatter keys (`aliases`, `tags`, `Related`, `xref_id`, etc.) at the top of the file.
   - Never break or rewrite `[[wikilinks]]`, `![[embeds]]`, `> [!callout]` blocks, or inline `#tags`.
3. **Default Mode = Lossless Merge + Structural Cleanup:**
   - Do **not** condense or summarize away caveats, prompts, examples, or edge-case notes unless the user explicitly asks to shorten/summarize.
4. **Sensitive / NSFW Notes:**
   - If the user asks not to echo sensitive/NSFW content in chat, edit the file directly on disk and report only structural summaries, file links, and audit/token metrics.

## Execution Workflow

### Step 1: Pre-Edit Scan & Large-File `.bak` Snapshot
Run `md_audit.py scan` first (resolve `scripts/md_audit.py` relative to this `SKILL.md` if `%USERPROFILE%\.agent-templates` is absent):

```powershell
python "%USERPROFILE%\.agent-templates\skills\markdown-organizer\scripts\md_audit.py" scan "<target.md>" --auto-backup --json
```

- `--auto-backup` creates `<target.md>.bak` automatically when the file exceeds `300` lines or `15 KB` (use `--backup` to force on smaller files).
- Inspect the JSON output for:
  - `syntax_issues`: unclosed code/Mermaid fences, ragged table rows, stray paste labels (`Plaintext`, `Bash`, `Code snippet`, `Copy code`), excessive blank runs (`4+`), unclosed frontmatter.
  - `duplicates`: repeated headings, duplicate URLs, exact repeated long lines, `# version 1` / `# version 2` markers, and AI conversational filler lines.
  - `stats`: current lines, chars, words, and token estimates (`tokens_chars_4`, `tokens_dense_md`, `tokens_bpe_est`).

### Step 2: Read & Map the Full Document
- Read `<target.md>` completely in bounded slices (`StartLine`/`EndLine`, keeping each read under ~450 lines / 46 KB) before editing.
- Build a merge plan:
  - **Multi-Paste & Version Merges:** Pick the newest/richest version as the primary structure, then fold unique entries, prices, context limits, tips, and diagrams from older versions into the unified tables/sections.
  - **Untagged Tables & Scattered Sections:** Group related tables under clear `##` / `###` headings and move misplaced rows/tables to their proper section.

### Step 3: Write the Organized, Deduplicated File (UTF-8 No-BOM)
Apply these structural rules when writing `<target.md>`:
- **Deduplicate cleanly:** Merge duplicate list items and table rows while preserving every unique attribute/note from all occurrences.
- **Repair broken syntax:** Close or fix truncated fences (replace broken snippets with complete equivalents elsewhere in the file if present), fix ragged table column counts, remove stray copy-button labels before code blocks, and add explicit fence languages (`text`, `bash`, `mermaid`, etc.).
- **Strip AI chat filler:** Remove conversational prompts/openers/closers (*"Straight answer first..."*, *"Want me to filter..."*, *"Let me know if..."*) and collapse `3+` blank lines down to `1`.
- **Keep clean hierarchy:** Use plain Markdown headings (`#` → `##` → `###`), clean tables, and a compact top Table of Contents on long reference docs (`> 200` lines).

### Step 4: Post-Edit Lossless Integrity Audit & `.bak` Cleanup
Run `md_audit.py verify` comparing `<target.md>.bak` against `<target.md>`:

```powershell
python "%USERPROFILE%\.agent-templates\skills\markdown-organizer\scripts\md_audit.py" verify "<target.md>.bak" "<target.md>" --cleanup-bak --json
```

- **Fail-Closed `.bak` Gate:** If `passed` is `false` (any `missing_urls`, `missing_wikilinks`, `missing_frontmatter_keys`, `missing_code_ids`, `missing_prices`, `missing_entities`, `critical_syntax_issues`, or `utf8_bom_present`), `md_audit.py` **blocks `.bak` deletion** and exits with code `1`.
- **Auto-Repair Loop:** Inspect the `missing` fields in the JSON output, restore any accidentally dropped items in `<target.md>`, and re-run `verify ... --cleanup-bak --json` until `passed` is `true` and `backup.deleted` is `true`.
- Only pass `--allow-drop` if the user explicitly instructed you to delete or trim specific sections.

### Step 5: Report Results & Token Savings
Reply concisely with:
1. Summary of merged sections, deduplicated entries, and repaired syntax.
2. Before → After metrics (`lines`, `chars`, `words`, and estimated token range clearly labeled as estimates).
3. Confirmation that the lossless integrity audit passed and the temporary `.bak` was cleaned up.
