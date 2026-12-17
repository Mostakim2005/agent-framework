---
name: markdown-organizer
description: >-
  Use when organizing, deduplicating, merging multi-paste/multi-version notes, or repairing
  syntax in Markdown files or Obsidian vaults. Runs scripts/md_audit.py for vault scans,
  incoming [[Note#Heading]]/^block-id backlink protection, Dataview/Tasks/callout safety,
  .bak-gated lossless verification, and token estimates. Do NOT use for code-vs-docs repo
  staleness (use repo-sync).
---

# Markdown & Obsidian Vault Organizer (`markdown-organizer`)

Turns sprawling, multi-paste, or multi-version Markdown notes and Obsidian vault files into clean, single-source-of-truth Markdown **without dropping unique data or breaking vault links**.

## Scope & Guardrails

1. **In-Repo Docs Guardrail (`repo-sync` Boundary):**
   - Do **NOT** use this skill to audit code-vs-docs staleness or template parity on `docs/PRODUCT.md`, `docs/DECISIONS_AND_TRAPS.md`, `docs/ARCHITECTURE.md`, or `./AGENTS.md`—use `skills/repo-sync/SKILL.md` for that.
   - Only clean/deduplicate an in-repo `.md` file when explicitly asked, preserving all `` `path/to/file.ext :: symbolName` `` anchors, `Verified By:` lines, and plain-Markdown headings intact.
2. **Obsidian Vault Safety (Non-Negotiable):**
   - Preserve YAML frontmatter keys (`aliases`, `tags`, `Related`, `xref_id`, etc.) at the top of the file.
   - Never break or drop `[[wikilinks]]`, `![[embeds]]`, `^block-id` markers, `> [!callout]` headers, `%%comments%%`, inline `#tags`, task checkboxes (`- [ ]`, `- [x]`, `- [/]`, `- [-]`), Dataview inline fields (`key:: value`), or executable plugin blocks (`dataview`, `dataviewjs`, `tasks`, `tracker`, `templater`, `meta-bind`, `button`, `kanban`, `ad-*`).
   - **Incoming Backlink Protection (`--vault`):** If other notes in the vault link to `[[ThisNote#Heading]]` or `[[ThisNote#^block-id]]`, **never rename or remove those referenced headings or block IDs**.
3. **Default Mode = Lossless Merge + Structural Cleanup:**
   - Do **not** condense or summarize away caveats, prompts, examples, or edge-case notes unless the user explicitly asks to shorten/summarize. If split/archive/condense intent or conflicting note versions are ambiguous, confirm via `skills/interactive-gate/SKILL.md`.
4. **Sensitive / NSFW Notes:**
   - If the user asks not to echo sensitive/NSFW content in chat, edit the file directly on disk and report only structural summaries, file links, and audit/token metrics.

## Execution Workflow

*(Resolve `scripts/md_audit.py` relative to this `SKILL.md` if `%USERPROFILE%\.agent-framework` is absent.)*

### Optional Step 0: Vault-Wide Triage (`vault-scan`) & Ensuring Obsidian Is Open
When working on an Obsidian vault—especially if you plan to **rename or move notes**—ensure Obsidian is open first so Obsidian's native *"Automatically update internal links"* updates all `[[wikilinks]]` and embeds across the vault:

```powershell
python "%USERPROFILE%\.agent-framework\skills\markdown-organizer\scripts\md_audit.py" ensure-obsidian --vault-name "<VaultName>" --json
python "%USERPROFILE%\.agent-framework\skills\markdown-organizer\scripts\md_audit.py" vault-scan "<vault_dir>" --ensure-obsidian --top 25
```

- `ensure-obsidian` checks `http://127.0.0.1:27125/health` (Obsidian Agent Manager) and `Obsidian.exe`; if closed, it launches Obsidian (looking up `ecosystem-registry.json` / `%LOCALAPPDATA%\Programs\Obsidian\Obsidian.exe` or `obsidian://open?vault=...`) as an independent desktop app and waits for the bridge.
- **Link-Safe Note Renames & Moves:** Never use raw `mv` / `Move-Item` / `os.rename()` on Obsidian notes. With Obsidian open, rename/move notes via **Obsidian Agent Manager** (`obsidian_move_note` / `app.fileManager.renameFile`)—or native `obsidian rename` / `obsidian move` if CLI is enabled in Obsidian Settings—so Obsidian updates all backlinks automatically.
- **Heading Trap Even When Obsidian Is Open:** Obsidian auto-updates `[[Note]]` links on file renames, **not** `[[Note#Heading]]` links when you edit a heading inside a file. Always keep `--vault "<vault_dir>"` on `scan` and `verify` so `md_audit.py` blocks breaking incoming `#Heading` or `^block-id` anchors.

### Step 1: Pre-Edit Scan, Backlink Check & Safe `.bak` Snapshot
Run `md_audit.py scan` on the target note. Pass `--vault "<vault_dir>"` for Obsidian notes so incoming `#Heading` and `^block-id` anchors are listed, and optionally `--backup-dir "<temp_bak_dir>"` to keep `.bak` files outside the active Obsidian Sync folder:

```powershell
python "%USERPROFILE%\.agent-framework\skills\markdown-organizer\scripts\md_audit.py" scan "<target.md>" --vault "<vault_dir>" --auto-backup --backup-dir "%TEMP%\md-organizer-bak" --json
```

- `--auto-backup` creates a `.bak` copy automatically when the file exceeds `300` lines or `15 KB` (use `--backup` to force on smaller files; omit `--backup-dir` for a sidecar `<target.md>.bak`).
- Inspect the JSON output for:
  - `backlinks`: `referenced_headings` and `referenced_block_ids` that must stay verbatim.
  - `syntax_issues`: unclosed code/Mermaid fences, unclosed `%%` comments, ragged table rows, stray paste labels (`Plaintext`, `Bash`, `Code snippet`, `Copy code`), excessive blank runs (`4+`), unclosed frontmatter.
  - `duplicates`: repeated headings, duplicate URLs, exact repeated long lines, `# version 1` / `# version 2` markers, and AI conversational filler lines.
  - `obsidian`: frontmatter keys, callouts, Dataview fields, plugin code blocks, task counts, and block IDs.
  - `stats`: current lines, chars, words, and token estimates (`tokens_chars_4`, `tokens_dense_md`, `tokens_bpe_est`).

### Step 2: Read & Map the Full Document
- Read `<target.md>` completely in bounded slices (`StartLine`/`EndLine`, keeping each read under ~450 lines / 46 KB) before editing.
- Build a merge plan:
  - **Multi-Paste & Version Merges:** Pick the newest/richest version as the primary structure, then fold unique entries, prices, context limits, tips, and diagrams from older versions into unified tables/sections.
  - **Untagged Tables & Scattered Sections:** Group related tables under clear `##` / `###` headings and move misplaced rows/tables to their proper section.

### Detailed Repair Rules, Obsidian Anchor Protection & Verification
See [references/audit-rules.md](references/audit-rules.md) for the full deduplication taxonomy, Dataview/Tasks/callout safety rules, incoming backlink protection, and `.bak`-gated lossless verification checklist.

## Responsibilities (Obsidian Suite)
- `markdown-organizer` (this skill): Repair, deduplicate, and clean up **existing** notes.
- `obsidian-note-capture`: File and triage **new** notes/captures into the vault.
- `obsidian-pentagram-formats`: Single canonical formatting/schema reference (Markdown, Properties, `.base`, `.canvas`).
- Third-party `obsidian` plugin skills: Raw Obsidian CLI, headless, and official syntax helpers.
