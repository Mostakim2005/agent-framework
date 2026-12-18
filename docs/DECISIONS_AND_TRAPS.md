# Agents Framework — Decisions & Traps (`DECISIONS_AND_TRAPS.md`)

Durable architectural decisions, rejected-approach tombstones, and operational traps for `.agent-framework`. Append or mark superseded (`Status: Superseded by <Title>`); never silently delete history.

---

### Universal Format & Tool-Presence Routing
* **Status:** Active
* **Provenance:** `[Explicit]` user decision
* **Decision Maker:** Human
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Per-harness Markdown overlays (`harnesses/*.md`), `quirks_file` fields, and `sync-all.ps1 -CompileOverlays`. They duplicated `sync-manifest.json` capabilities, caused duplicate-directive warnings, and forced agents to detect harness IDs instead of checking available tools.
* **Chosen:** Single universal `AGENTS.md` + `SKILL.md` routed by tool presence (`AGENTS.md` Step 1.5, `skills/interactive-gate/SKILL.md`). Harness-specific adapter configs (MCP formats, hooks paths, skill roots) live strictly in `sync-manifest.json` and scripts.

### Single Shared Skill Delivery Root (`~/.agents/skills`)
* **Status:** Active
* **Provenance:** `[Explicit]` user decision (verified against Antigravity, Codex CLI, and OpenCode docs)
* **Decision Maker:** Human
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Copying core skills into 4 separate harness roots (`.gemini/config/skills`, `.agents/skills`, `.codex/skills`, `.config/opencode/skills`).
* **Chosen:** Deliver all active `skills/` + `vendor/skills/` once into `~/.agents/skills/`. Retire `.gemini/config/skills` via `sync-all.ps1 :: Invoke-RetireSkillRoot`. Harnesses with `reads_agents_skills: true` and `plugin_sync_mode: "skills_only"` receive only flattened plugin skills in their harness-specific `skills_root`.

### Master-Copy-First Pipeline
* **Status:** Active
* **Provenance:** `[Explicit]` user decision
* **Decision Maker:** Human
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Editing installed skill/plugin copies directly under `~/.agents/skills/` or `~/.gemini/config/plugins/`.
* **Chosen:** Every own or reused skill/plugin has its master (or tracked source) inside `.agent-framework` (`skills/`, `vendor/skills/`, `plugins/`, `project-skills/`). Edits happen in `.agent-framework` first and distribute outward via `sync-all.ps1`.

### Generic Project-Type Skill Binding (`projectTypes`)
* **Status:** Active
* **Provenance:** `[Explicit]` user decision
* **Decision Maker:** Human
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Binding project-specific skills to mutable project names (`sync-manifest.json -> project_skills`) or keeping a hardcoded `game-development/` folder.
* **Chosen:** Store project-scoped skills in `project-skills/` and map generic project types + aliases in `inventory/project-types.json` (`game-dev`, `stem-lab`, `library-catalog`). `sync-all.ps1` matches `projectTypes` on entries in `~/.local/share/ecosystem-registry.json` and syncs into `<repo>\.agents\skills\`.

### Public Repo Vendoring & Licensing Policy
* **Status:** Active
* **Provenance:** `[Explicit]` user decision + public-repo audit
* **Decision Maker:** Human
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Committing unlicensed or oversized (>5 MB, e.g., `archify`) third-party skills into public `Mostakim2005/agent-framework`.
* **Chosen:** Track all vendored skills in `inventory/skills.json` (`source_url`, `ref`, `license`) and keep local master copies in `vendor/skills/` (`.gitignore` excludes unlicensed/oversized dirs; see `vendor/README.md`).

### Obsidian Suite Consolidation & Superpowers Retirement
* **Status:** Active
* **Provenance:** `[Explicit]` user decision
* **Decision Maker:** Human
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Keeping `superpowers` active alongside duplicated framework skills (`systematic-debugging`, `test-driven-development`, `verification-before-completion`, `using-git-worktrees`, `code-review-rigor`).
* **Chosen:** Group `obsidian-note-capture`, `markdown-organizer`, and `obsidian-pentagram-formats` into `plugins/obsidian-suite/` with explicit non-overlapping responsibilities; retire `superpowers` (`status: pending-removal` in `inventory/plugins.json`).

### WindowsApps Python Stub Trap
* **Status:** Active
* **Provenance:** Verified via live Windows shell (exit 9009)
* **Decision Maker:** Agent — Verified by Test
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Using bare `Get-Command python` or `command -v python3 || command -v python` without probing `py -3` first.
* **Chosen:** Always resolve `py -3` first and probe with `-c "import sys"` (skipping `*\WindowsApps\*` stubs) in `sync-all.ps1 :: Resolve-PythonExe`, `skills/repo-sync/scripts/doc_graph.py :: _render_hooks`, and `templates/local-ci.ps1`.

### Legacy `docs-update` Shim Deprecation
* **Status:** Active (temporary compat)
* **Provenance:** Verified against sibling repos (`Doujin Manager`, `EE STEM Lab`, `ZLib Manager`)
* **Decision Maker:** Agent — Approved by Human
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Deleting `skills/docs-update/scripts/docs_update.py` immediately before sibling `local-ci.ps1` scripts migrate, or syncing it as a skill into harness roots.
* **Chosen:** Exclude `skills/docs-update` (no `SKILL.md`) from harness sync, mark `status: deprecated` in `inventory/skills.json`, and leave `TEMP_SYNC_agent-framework.md` notes in sibling repos to migrate to `skills/repo-sync/scripts/docs_update.py`.

### OpenCode Model Selector Skill & Empirical Model Probing
* **Status:** Active
* **Provenance:** `[Explicit]` user request 2026-12-18 + live probe of all 123 catalog models
* **Decision Maker:** Human
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** Treating catalog presence, `enabled` flags, or `opencode auth list` as proof a model is usable (2026-12-18: 123 listed, only 10 answered — expired ChatGPT sign-in still catalogs 16 OpenAI rows, Cloudflare Gateway authorized some upstreams only, Groq/SubQ shell-env keys invisible to the Desktop service); hiding models via picker-UI toggles (not scriptable/restorable); deleting unusable providers from config instead of hiding with a recorded reason (loses one-step restore after top-up).
* **Chosen:** `skills/opencode-model-selector/` — `probe_models.py` sends one tiny archived message per unique `provider/modelID` and classifies from wire evidence (step `cost` for free-vs-paid, auth patterns before balance, bounded timeouts), `dedupe_models.py` keeps one working copy per model identity (free > paid, cheaper, standard over `:tee`, direct over aggregator) and hides the rest via `disabled:true` on both modelID and catalog-id keys (OpenAI `*-fast` rows survive modelID-only hides), and `restore_models.py` unhides by provider/category from the `hidden-models-<date>.json/.md` list written next to the config backup. Full reasoning: `skills/opencode-model-selector/references/rationale-and-findings.md`.
