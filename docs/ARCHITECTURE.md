# Agents Framework Architecture

## 1. Single-Source Delivery Pipeline
- **Master Repository:** `%USERPROFILE%\.agent-framework\` is the sole source of truth for universal rules (`AGENTS.md`), own global skills (`skills/`), vendored third-party skills (`vendor/skills/`), own plugins (`plugins/`), project-type skills (`project-skills/`), lifecycle hooks (`hooks/`), and inventory metadata (`inventory/`).
- **Universal Rules (`AGENTS.md`):** Linked (SymbolicLink -> HardLink -> copy fallback) into every harness target declared in `sync-manifest.json` by `sync-all.ps1`. There are no per-harness Markdown overlays; rules route by tool presence.
- **Shared Skill Delivery Root (`~/.agents/skills`):** `sync-all.ps1` delivers all active `skills/` (directories containing `SKILL.md`) plus `vendor/skills/` once into `~/.agents/skills/`. Harnesses with `reads_agents_skills: true` (Antigravity, Codex, OpenCode) discover them directly; harnesses with `plugin_sync_mode: "skills_only"` receive only flattened plugin skills in their harness-specific `skills_root`. Retired roots (e.g., `.gemini/config/skills`) are cleaned safely via `sync-all.ps1 :: Invoke-RetireSkillRoot`.
- **Native Plugins (`plugins/`):** Synced natively into `~/.gemini/config/plugins/` for Antigravity (`llm`, `blender-skills`, `study-pentagram`, `topic-manager`, `obsidian-suite`).
- **Project-Type Skills (`project-skills/`):** Bound to generic project types in `inventory/project-types.json` (`game-dev`, `stem-lab`, `library-catalog`) rather than mutable project names. `sync-all.ps1` matches `projectTypes` on entries in `~/.local/share/ecosystem-registry.json` and syncs the union of matching skills into `<repo>\.agents\skills\`.

## 2. Inventory & Harness Manifest
- `inventory/skills.json`: Canonical ledger of every own, vendored, plugin, and project skill (`id`, `kind`, `pack`, `path`, `source`, `source_url`, `ref`, `license`, `status`).
- `inventory/plugins.json`: Tracks own-framework plugins, own-repo plugins (e.g., `context-monitor`), and marketplace plugins.
- `inventory/project-types.json`: Maps generic project types and aliases to `project-skills/` bundles.
- `sync-manifest.json`: Harness adapter config only (`agents_target`, `reads_agents_skills`, `skills_root`, `plugins_root`, `plugin_sync_mode`, `mcp`, `hooks`, `retired_skill_roots`).

## 3. Three-Layer Automation
1. **Session & Turn Checkpoints (`scripts/checkpoint.py` + `hooks/antigravity.hooks.json`):** Deployed into `~/.gemini/config/hooks.json` via `sync-all.ps1` Step 2f (merged by top-level named key `agent-framework-checkpoint`). Runs `boot` on `SessionStart`, `track` on `PostToolUse`, and `finish` on `Stop` (with `continuationActive` and hash deduplication so it never loops).
2. **Global Git Hooks (`skills/repo-sync/scripts/doc_graph.py :: _render_hooks`):** Installed to `~/.git-hooks/` (`pre-commit` runs `scripts/validate-repo.py`; `post-commit` / `post-merge` spawn detached `gitnexus analyze` and `doc_graph.py hook-sync`).
3. **Nightly Maintenance (`scripts/nightly.py` + `scripts/register-nightly.ps1`):** Re-indexes stale registered GitNexus repos, refreshes `doc-graph.json` + RAG, checks ecosystem contracts, runs `ci_validate.py`, and writes `%LOCALAPPDATA%\agent-framework\nightly-report.json` (surfaced by `checkpoint.py boot`).

## 4. Traps & Guardrails
- **WindowsApps Python Stub Trap:** Bare `python` / `python3` on Windows may resolve to Microsoft Store stubs (exit 9009). Always resolve `py -3` first (`sync-all.ps1 :: Resolve-PythonExe`, `doc_graph.py :: _render_hooks`, `templates/local-ci.ps1`).
- **Public Repo Licensing Policy (`vendor/README.md`):** `Mostakim2005/agent-framework` is public. Unlicensed or oversized (>5 MB) vendored skills are gitignored and tracked via `inventory/skills.json`.
- **Legacy `docs-update` Shim:** `skills/docs-update/scripts/docs_update.py` is deprecated (no `SKILL.md`, excluded from harness sync) and kept temporarily for sibling `local-ci.ps1` compatibility until `TEMP_SYNC_agent-framework.md` notes are folded.
