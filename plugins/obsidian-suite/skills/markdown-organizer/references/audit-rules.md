# markdown-organizer — Reference Details

### Step 3: Write the Organized, Deduplicated File (UTF-8 No-BOM)
Apply these structural rules when writing `<target.md>`:
- **Deduplicate cleanly:** Merge duplicate list items and table rows while preserving every unique attribute/note from all occurrences.
- **Repair broken syntax:** Close or fix truncated fences (replace broken snippets with complete equivalents elsewhere in the file if present), fix ragged table column counts, remove stray copy-button labels before code blocks, and add explicit fence languages (`text`, `bash`, `mermaid`, etc.).
- **Strip AI chat filler:** Remove conversational prompts/openers/closers (*"Straight answer first..."*, *"Want me to filter..."*, *"Let me know if..."*) and collapse `3+` blank lines down to `1`.
- **Keep clean hierarchy & plugin safety:** Use plain Markdown headings (`#` → `##` → `###`), keep multi-line `> [!callout]` `>` prefixes unbroken, never alter `dataview`/`tasks` fenced blocks or task status markers, and add a compact top Table of Contents on long reference docs (`> 200` lines).

### Step 4: Post-Edit Lossless Integrity Audit & `.bak` Cleanup
Run `md_audit.py verify` comparing the `.bak` snapshot against `<target.md>`:

```powershell
python "%USERPROFILE%\.agent-framework\skills\markdown-organizer\scripts\md_audit.py" verify "<bak_path>" "<target.md>" --vault "<vault_dir>" --mode auto --cleanup-bak --json
```

- **Entity Strictness (`--mode`):**
  - `auto` (default): uses `catalog` mode when bold list/table entries outnumber inline bold prose, and `note` mode otherwise.
  - `catalog`: missing bolded table/list entries fail verification (ideal for directories, model tables, game lists).
  - `note`: narrative inline bold emphasis is reported under `warnings.missing_inline_bold` instead of blocking `.bak` cleanup (ideal for study/essay notes).
- **Fail-Closed `.bak` Gate:** If `passed` is `false` (any `missing` items, `broken_incoming_headings`, `broken_incoming_block_ids`, `modified_plugin_blocks`, `task_status_mismatch`, `critical_syntax_issues`, or `utf8_bom_present`), `md_audit.py` **blocks `.bak` deletion** and exits with code `1`.
- **Auto-Repair Loop:** Restore any accidentally dropped items or broken incoming anchors in `<target.md>`, then re-run `verify ... --cleanup-bak --json` until `passed` is `true` and `backup.deleted` is `true`.
- Only pass `--allow-drop` if the user explicitly instructed you to delete or trim specific sections.

### Step 5: Report Results & Token Savings
Reply concisely with:
1. Summary of merged sections, deduplicated entries, and repaired syntax (plus any preserved incoming backlinks/plugin blocks).
2. Before → After metrics (`lines`, `chars`, `words`, and estimated token range clearly labeled as estimates).
3. Confirmation that the lossless integrity audit passed and the temporary `.bak` was cleaned up.
