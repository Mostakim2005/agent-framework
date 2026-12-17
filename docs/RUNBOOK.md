# Agents Framework Operations Runbook (`docs/RUNBOOK.md`)

Operational guide for humans and non-frontier models (AA Index 30–35) to verify, sync, and maintain Agents Framework (`Mostakim2005/agent-framework`) as one coherent system.

## 1. Quickstart Commands
- **Full 6-Stage Health Check (Read-Only):** `.\doctor.bat` (or `.\doctor.bat --json`, or `.\doctor.bat --wake-rag` to temporarily wake `RAG Manager` and ingest changed docs)
- **Health Check + Live Harness Sync:** `.\doctor.bat --fix`
- **Sync All 6 Harnesses + Doc Graph + Push:** `.\run-sync.bat`
- **Extract Section 8 Live Preferences:** `.\run-extract.bat`
- **Find Pinpoint Doc Impact After Edits:** `python skills/repo-sync/scripts/doc_graph.py impact --git-diff .`
- **Toggle Auto-Wake RAG on Git Commits:** `doc-rag-toggle on|off|status` (or `python skills/repo-sync/scripts/doc_graph.py rag-toggle on|off|status`)
- **Install/Check Global Git Hooks (`pre-commit`, `post-commit`, `post-merge`):** `python skills/repo-sync/scripts/doc_graph.py hooks install|status`
- **Verify Cross-Repo Contracts & Ports:** `python skills/ecosystem/scripts/ecosystem_doctor.py --contract --json`

## 2. How the Whole System Fits Together

| Subsystem | Canonical Script / File | Role |
| :--- | :--- | :--- |
| **Global Rules** | `AGENTS.md` | Always-on invariants, triage gate, lifecycle skill triggers, and 1-line skill index |
| **Harness Sync & Hooks** | `sync-manifest.json` + `inventory/*.json` + `hooks/` + `sync-all.ps1` | Links `AGENTS.md` across 6 harnesses, delivers core+vendored skills once to `~/.agents/skills`, syncs own plugins + `project-skills/` by `projectTypes`, merges Antigravity `hooks.json` (`scripts/checkpoint.py`), and refreshes `doc-graph.json` + RAG sync. See `docs/ARCHITECTURE.md`, `docs/DECISIONS_AND_TRAPS.md`, and `docs/SKILL_INTAKE.md`. |
| **Doc Impact Graph** | `skills/repo-sync/scripts/doc_graph.py` | Bidirectional `code <-> doc` & `@contract::` graph with exact `heading (L#)` locations + SHA-256 incremental `sync-rag` into `RAG Manager` (`codebase-docs`) |
| **Shared Contracts** | `PC Manager/contracts/` + `ecosystem_doctor.py --contract` | Modular single source of truth for ports, security, Pentagram interop, and active initiatives |
| **Directive Governance** | `skills/framework-authoring/SKILL.md` + `scripts/sync_skill_index.py` + `scripts/ci_validate.py` | Enforces placement, duplicate-directive checks, wording/sequencing quality, negative triggers, pack membership, and project-skill distribution |

## 3. Targeted Test & Smoke Matrix

| Area | Targeted Unit Test | 1-Line Smoke Check |
| :--- | :--- | :--- |
| Framework hygiene & skill index | `python -m unittest tests/test_sync_skill_index.py -v` | `python scripts/ci_validate.py` |
| Cross-repo doc graph & RAG sync | `python -m unittest tests/test_doc_graph.py -v` | `python skills/repo-sync/scripts/doc_graph.py index --json` |
| MCP sync, harness adapters & lazy proxy | `python -m unittest tests/test_sync_mcps.py tests/test_harness_adapters.py tests/test_ecosystem_mcp_proxy.py -v` | `python skills/ecosystem/scripts/ecosystem_doctor.py --contract --json` |
| Markdown organizer package | `python -m unittest tests/test_md_audit.py -v` | `python skills/markdown-organizer/scripts/md_audit.py --help` |
| Power profiles & targeted AV scan | `python -m unittest tests/test_power_profiles.py tests/test_targeted_av_scan.py -v` | `python skills/targeted-av-scan/scripts/targeted_av_scan.py scan --dry-run --json` |
| Full suite | `python -m unittest discover -s tests -p "test_*.py" -v` | `.\doctor.bat --json` |

## 4. Common Failures -> Exact Fix

| Symptom | Cause | Exact Fix |
| :--- | :--- | :--- |
| `ci_validate.py` warns on duplicate directive or missing `Do NOT` | Same instruction appears in 2+ files or skill lacks a negative trigger | Keep one canonical home + 1-line pointer elsewhere, and add `Do NOT use for...` in frontmatter |
| `sync_skill_index.py --check` fails | New skill missing from `AGENTS.md` Section 5 or `sync-manifest.json` | Add 1-line trigger in `AGENTS.md` Section 5 and pack entry in `sync-manifest.json` |
| `doc_graph_and_rag` reports `WARN (rag=rag_offline)` | `RAG Manager` daemon (`:27130`) is stopped | Run `.\doctor.bat --wake-rag` (or `python skills/repo-sync/scripts/doc_graph.py sync-rag --wake --json`) |
| `sync-all.ps1` refuses to commit | Untracked `TEMP_*.md`, `HANDOVER.md`, or `.env` in repo | Fold durable facts into `docs/` and delete the temporary file |
