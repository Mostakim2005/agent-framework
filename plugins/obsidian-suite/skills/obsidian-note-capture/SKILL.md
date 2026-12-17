---
name: obsidian-note-capture
description: >-
  Use when creating or filing new notes into Obsidian (Zettelkasten), ingesting raw captures
  from Google Keep, X/Twitter, Reddit, Facebook, YouTube transcripts, or Web Clipper, deciding
  Standalone vs. Fold-In placement, or organizing third-party opinions losslessly with a
  Triage Card confirmation. Do NOT use for post-hoc deduplication/syntax repair of existing
  notes (use markdown-organizer), raw .base/.canvas syntax lookup (use obsidian-pentagram-formats),
  or code-vs-docs repo sync (use repo-sync).
---

# Obsidian Note Capture & Triage (`obsidian-note-capture`)

Turns raw captures (Google Keep, X/Twitter, Reddit, Facebook, YouTube transcripts, Web Clipper, study notes) into clean, canonical `Zettelkasten` notes **without burning tokens reading the whole vault, breaking the 7-key schema, or losing original intent**.

## Core Rules
- **Single Source of Truth:** Always follow `C:\Users\kazir\Documents\Obsidian Vaults\Zettelkasten\AGENTS.md` (8-key YAML frontmatter including `Mastery: Unstudied | Learning | Solid | Mastered`, 5 `Type` values, multi-parent `Go Up`, `Inbox/` staging, and Folder Routing Table).
- **Naming & Alias Hygiene:** Follow `AGENTS.md` §9 (Title Case noun phrases, context in parens, zero underscore/kebab slugs or course codes; keep only real search-handle aliases — ban self-aliases and cross-note title collisions).
- **In-Note Summary Standard:** Every new or updated non-stub note starts with a `> [!abstract] Summary` callout (2–4 concise bullets) directly under `# Title` — for instant human skimming and cheap lines 1–25 AI scanning.
- **Triage Card Gate (Mandatory):** Never write directly to `Zettelkasten` on raw captures without first presenting a compact **Triage Card** (or one merged table for batches like Google Keep) via `interactive-gate` / `ask_question` and getting user approval.

## 5-Gate Capture Pipeline

### Gate 1 — Signal & Layer Check
Classify where the capture belongs in the 4-layer Pentagram:
1. **`Zettelkasten` (Keep):** Durable personal knowledge, distilled concept, notable claim/event, reusable reference, or active project.
2. **`RAG Manager` Only (Raw Archive):** Long raw transcripts, full articles, or unedited source dumps — ingest into `RAG Manager` without cluttering `Zettelkasten`.
3. **Discard:** Ephemeral noise, duplicate links, or low-value hot takes.

### Gate 2 — 3-Tier Progressive Discovery (Zero Token Burn)
Never scan all 635+ vault files. Always search in strict tier order:
1. **Tier 0 — Vault Map (~2 KB):** Read `Zettelkasten\System\Vault Map.md` to see all Domain Hubs and MOCs at a glance.
2. **Tier 1 — Semantic + Keyword Search:**
   - Primary: `rag_search` (`mode: hybrid` or `summary`, scoped by `cluster`/`domain`) when `RAG Manager` (`:27130`) is online.
   - Offline fallback: `obsidian_search_vault` or `glob` on filenames + `grep` on `aliases`, `tags`, and `Go Up`.
3. **Tier 2 — Lines 1–25 Scan, Then Selective Full Read:**
   - Read **only lines 1–25** of candidate notes (captures the 7-key frontmatter + `> [!abstract] Summary`).
   - Full-read only the **top 1–3 matching notes** before deciding Fold-In vs. Standalone.

### Gate 3 — Standalone vs. Fold-In & Placement
- **Fold into existing note** when the capture adds an example, counter-argument, claim, resource link, or sub-detail to an existing topic (`AGENTS.md` §13: everything about a concept lives on that concept's note).
- **Create standalone note** when it is a distinct concept, event/claim, person, resource, or project with:
  - Exact folder from `Zettelkasten\AGENTS.md` **Folder Routing Table**
  - Exact `Type` (`Academic`, `Non-Academic`, `Resource`, `Smart-Project`, `Area-Ongoing`)
  - One or more `Go Up` parents (multi-parent DAG), 3–5 `Related` links, 1–4 kebab-case `tags`, `Mastery` (`Unstudied | Learning | Solid | Mastered`, blank on non-study notes), and `Last Retrieved: DD-MM-YYYY` (Academic/Resource only, blank on stubs).

### Gate 4 — Lossless Cleanup & Third-Party Attribution
- Strip platform noise (UI chrome, filler, ad reads, redundant timestamps) and restructure messy prose into clear headings/bullets.
- **Lossless intent:** Preserve original claims, nuances, caveats, and key wording — never flatten a specific argument into vague platitudes.
- **Attribute third-party opinions:** Wrap external claims/opinions (X, Reddit, Facebook, YouTube speakers) in a `> [!quote] Source / Claim` callout with author/handle, platform, URL, and date so external opinions stay visibly separate from your own verified synthesis.

### Gate 5 — Triage Card Confirmation, Write & Sync
1. Present the **Triage Card** (or merged batch table for Google Keep) showing: Decision (`Keep` / `RAG-only` / `Discard`), Action (`Standalone` vs. `Fold into [[Note]]`), Folder, `Type`, `Go Up`, `Related`, `tags`, and the `> [!abstract] Summary` + cleaned preview.
2. On approval:
   - Write via `obsidian-agent-manager` (`obsidian_create_note` / `obsidian_edit_note`) or direct UTF-8 write (moving processed captures out of `Inbox/` if staged there).
   - Run `scripts/sync_vault_graph.py --apply --rebuild-map` to auto-sync `Go Down` from `Go Up` and refresh `System/Vault Map.md` (never maintain `Go Down` by hand).
   - Trigger incremental `rag_sync_vault` (when `RAG Manager` is online) so SQLite FTS5 + embeddings update in place via `content_hash` while preserving `xref_id`.

## Templates & Source Recipes
See [references/capture-triage.md](references/capture-triage.md) for Google Keep batch triage, X/Twitter, Reddit, Facebook, and YouTube transcript recipes, plus exact Triage Card and note templates.

## Responsibilities (Obsidian Suite)
- `obsidian-note-capture` (this skill): File and triage **new** notes/captures into the vault.
- `markdown-organizer`: Repair, deduplicate, and clean up **existing** notes.
- `obsidian-pentagram-formats`: Single canonical formatting/schema reference (Markdown, Properties, `.base`, `.canvas`).
- Third-party `obsidian` plugin skills: Raw Obsidian CLI, headless, and official syntax helpers.
