---
name: pentagram-study-bridge
description: >-
  Use when working across the local 5-App Pentagram ecosystem: DeepTutor (CLI, Web UI, knowledge
  bases), Obsidian (Zettelkasten vault via Obsidian Agent Manager MCP), RAG Manager, Anki Desktop
  (AnkiConnect), GaussBoard, Paradee TTS, and Gemini Notebook study packs. Triggers on studying with
  DeepTutor, searching personal books/notes, saving study notes/Bases/Canvases to Obsidian, or
  exporting quizzes/flashcards to Anki.
---

# Pentagram Study Bridge

Orchestrate study sessions across the user's local learning ecosystem without duplicating source artifacts or hardcoding secrets.

## 1. Live Discovery First

Before calling local services or CLIs, resolve paths and ports from:
- Registry: `%USERPROFILE%\.local\share\ecosystem-registry.json`
- Integration Contract: `%USERPROFILE%\Documents\Agentic Harness\Index & Flowcharts\ECOSYSTEM_INTEGRATION_CONTRACT.md`
- Local Secrets (read token only when needed; never print): `%USERPROFILE%\.local\share\ecosystem-secrets.json`

Canonical local endpoints (loopback `127.0.0.1` only):
- **DeepTutor Backend / Web:** `http://127.0.0.1:8001` / `http://127.0.0.1:3782`
  - CLI: `%USERPROFILE%\Documents\Agentic Harness\DeepTutor\.venv\Scripts\python.exe -m deeptutor_cli.main`
- **Obsidian (`Zettelkasten` vault):** `%USERPROFILE%\Documents\Obsidian Vaults\Zettelkasten`
  - Primary standalone bridge: **Obsidian Agent Manager** HTTP/MCP `http://127.0.0.1:27125` | CLI fallback: `cli-anything-obsidian.exe`
- **RAG Manager:** `http://127.0.0.1:27130` | CLI: `rag-manager`
- **AnkiConnect:** `http://127.0.0.1:8765`
- **Paradee TTS:** `http://127.0.0.1:8855`

> **Server Lifecycle Guardrail:** Never start persistent background servers with agent daemons (`IsDaemon=true`). If a local server (`DeepTutor`, `RAG Manager`, `Ollama`, etc.) is offline, check `server-manager` (`http://127.0.0.1:8790` or `%USERPROFILE%\.local\bin\server-manager.exe`) or ask the user to start it via Server Manager.

## 2. Routing Rules (One Canonical Owner per Artifact)

1. **Obsidian (`Zettelkasten` vault) — Standalone via Obsidian Agent Manager (`:27125`):**
   - **Vault-Filing Rule:** Always read `Zettelkasten\AGENTS.md` (Folder Routing Table + 7-key frontmatter) before creating or moving any note so it lands in its canonical folder with valid metadata.
   - Canonical owner of Markdown study notes, formula sheets, revision hubs, `.base` trackers, and `Whiteboards/*.canvas` mind maps.
   - Always use `obsidian-agent-manager` MCP (`obsidian_create_note`, `obsidian_edit_note`, `obsidian_manage_properties`, `obsidian_manage_base`, `obsidian_manage_canvas`, `obsidian_query_tasks`, `obsidian_toggle_task`, `obsidian_get_graph`, `obsidian_get_context`) for LaTeX-safe, `Ctrl+Z` undo-preserving, and `xref_id`-tagged operations.
   - For web/article clipping into `Zettelkasten`, prefer `tavily_extract` or `markitdown` / `liteparse` + `obsidian_create_note` (no `defuddle`/`knap` CLI needed).
   - If the optional official `obsidian` CLI is also enabled, reserve it for live UI/plugin-dev inspection or `obsidian-headless` Sync/Publish—never pass LaTeX (`\theta`) or Windows paths in `obsidian create content=`.
   - Include Pentagram YAML frontmatter when creating/updating study notes (see `obsidian-pentagram-formats`):
     ```yaml
     ---
     title: "Topic Title"
     date: YYYY-MM-DD
     xref_id: "xref_<stable-slug>"
     source_app: deeptutor
     tags: [study, <subject>]
     ---
     ```
2. **Three-Tier Knowledge & Research Routing:**
   - **Tier 1 (Canonical Local Engine): `RAG Manager (:27130)` + `E:\Books` + `DeepTutor (:8001)`** — Always query local indexed textbooks, past papers, and `Zettelkasten` vault notes (`hybrid|graph|associative|summary` modes) before external sources. For unindexed `E:\Books` catalog searches or Z-Library (`zacc` + `zlib` CLI) book acquisition, use the `alexandria-library` skill (`E:\Books\catalogs\search_books.py`, `zlib_fetch.py`, `ingest_sync.py`). When ingesting new books, skip scanned-only PDFs and ingest text-only (`--images none`) first, backfilling `page_image` chunks later via `backfill_images=True`.
   - **Tier 2 (Study Companion): Google Gemini Notebook (NotebookLM — Separate Gemini Web Quota)** — Isolated concept-cluster cloud notebooks (up to 50/100/300 sources each on Free/Plus/Pro; 500k words or 200 MB per PDF). Use Antigravity to curate related `E:\Books` PDFs + `Zettelkasten` notes per concept cluster, offload heavy reading Q&A, explanations, **Audio/Video Overviews**, **interactive Mind Maps**, instant slides, and quizzes to Gemini Web, then archive useful downloaded binaries under `E:\Books\_notebooklm\<cluster-slug>\` (never raw inside synced `Zettelkasten` folders) and run a **one-shot Antigravity ingest** into `Zettelkasten` + `DeepTutor` (mastery/staleness/preferred analogies) + `RAG Manager` (Whisper transcript + Concept Graph) + `GaussBoard` + `Anki`. Keep decoupled from core local health checks so the local Pentagram outlives the 1–2 year Student/AI Pro trials.
   - **Tier 3 (Live Web Fallback): `Tavily`** — Use when local RAG/DeepTutor KBs lack current facts or clean web extraction.
3. **DeepTutor (`:8001` / `:3782`)** — Use for interactive tutoring sessions, `deep_solve`, `deep_question`, `visualize`, `math_animator`, `mastery_path`, and KB queries (`deeptutor kb list`, `deeptutor kb search <kb> "<query>"`, `deeptutor run <capability> "<prompt>"`). Never run concurrent CLI chat turns while the `:8001` server is active.
4. **Anki Desktop (`:8765`)** — Canonical owner of active-recall flashcards and FSRS scheduling. After a study or quiz session, offer to convert missed concepts, definitions, or key equations into atomic Anki cards (`anki-add-notes` or AnkiConnect JSON RPC).

## 3. Standard Study Loop

1. **Ground:** Check `Zettelkasten` (`obsidian_search_vault` / `obsidian_get_graph`), `RAG Manager` (`rag_search`), and `DeepTutor` KBs (`deeptutor kb search`) for existing notes and textbook sections; fall back to `Tavily` only if missing.
2. **Teach & Drill:** Run Socratic explanation, verified derivations, or exam-style questions (pairing with `exam-board-coach`, `ee-fundamentals`, `esl-coach`, `math-coach`, or `learn-tutor`), and optionally generate a `Whiteboards/*.canvas` map or `GaussBoard` visual.
3. **Capture:** Write a concise `xref_id`-tagged summary note to `Zettelkasten` via `Obsidian Agent Manager`, push 3–8 targeted Anki cards for missed points, and optionally suggest bundling exported notes + chapter PDFs into a Gemini Notebook for Audio Overview review.
