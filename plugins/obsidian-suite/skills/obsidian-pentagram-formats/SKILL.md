---
name: obsidian-pentagram-formats
description: >-
  Standalone Obsidian formatting and file-schema guide for Zettelkasten vault notes (.md with wikilinks,
  callouts, embeds, YAML properties, LaTeX, xref_id), Obsidian Bases (.base views/formulas), and
  JSON Canvas (.canvas whiteboards). Use when creating or editing Obsidian notes, .base trackers, or
  .canvas mind maps via Obsidian Agent Manager without relying on external Obsidian plugins. Do NOT
  use for general Markdown outside Obsidian vaults.
---

# Obsidian Pentagram Formats (`obsidian-pentagram-formats`)

Standalone reference for creating rich Obsidian artifacts in `Zettelkasten` through **Obsidian Agent Manager (`127.0.0.1:27125` MCP)**—no official `obsidian` CLI or external `defuddle`/`knap` CLIs required.

## 1. Zettelkasten Note Conventions (`.md`)
- Always follow `Zettelkasten\AGENTS.md` (single source of truth for folder routing and frontmatter) and use `obsidian-note-capture` when triaging raw captures (Google Keep, X, Reddit, Facebook, YouTube transcripts).
- Always write notes containing LaTeX (`\theta`, `\frac`), Windows paths, or `>4 KB` text via `obsidian_create_note`, `obsidian_edit_note`, or direct UTF-8 file writes (never via shell CLI `content=` arguments).
- Use the canonical **8-key YAML frontmatter** (adding optional `xref_id` only when cross-linked to Pentagram apps like `DeepTutor`, `RAG Manager`, or `Anki`) and place a `> [!abstract] Summary` callout (2–4 bullets) directly under `# Title` on non-stub notes:
  ```yaml
  ---
  aliases:
    - "Alternative Name"
  tags:
    - "kebab-tag"
  Go Up:
    - "[[Parent Hub or MOC]]"
  Go Down:
  Related:
    - "[[Cousin or Cross-Domain Note]]"
  Type: Academic
  Mastery: Learning # Unstudied | Learning | Solid | Mastered (blank on non-study notes)
  Last Retrieved: DD-MM-YYYY
  xref_id: "xref_<stable-slug>" # optional, Pentagram cross-links only
  ---
  ```
- Wikilinks & embeds: `[[Note]]`, `[[Note#Heading|Alias]]`, `![[Note#^block-id]]`, `![[diagram.png|500]]`.
- Callouts: `> [!note] Title`, `> [!tip]`, `> [!warning]`, `> [!question]`, collapsible `> [!example]-`.
- Detailed specs: [PROPERTIES.md](references/PROPERTIES.md), [CALLOUTS.md](references/CALLOUTS.md), [EMBEDS.md](references/EMBEDS.md).

## 2. Obsidian Bases (`.base` YAML Views)
- Use `obsidian_manage_base` (MCP) to read/create/update `.base` files for book lists, syllabus trackers, and past-paper matrices.
- Core structure: `filters` (`and`/`or`/`not`), `formulas`, `properties`, `summaries`, and `views` (`table`, `cards`, `list`, `map`).
- Formula syntax & built-ins: [FUNCTIONS_REFERENCE.md](references/FUNCTIONS_REFERENCE.md).

## 3. JSON Canvas (`.canvas` Whiteboards)
- Store visual concept maps and study flowcharts under `Whiteboards/` using `obsidian_manage_canvas` (MCP).
- Valid JSON Canvas 1.0 schema: top-level `{ "nodes": [...], "edges": [...] }`.
- Node types: `text`, `file`, `link`, `group`; each node requires `id` (16-char hex/unique string), `type`, `x`, `y`, `width`, `height`. Keep `x`/`y` spaced generously (`>= 80 px` gaps) so nodes never overlap.
- Complete examples: [EXAMPLES.md](references/EXAMPLES.md).

## Responsibilities (Obsidian Suite)
- `obsidian-pentagram-formats` (this skill): Single canonical formatting/schema reference (Markdown, Properties, `.base`, `.canvas`).
- `obsidian-note-capture`: File and triage **new** notes/captures into the vault.
- `markdown-organizer`: Repair, deduplicate, and clean up **existing** notes.
- Third-party `obsidian` plugin skills: Raw Obsidian CLI, headless, and official syntax helpers.
