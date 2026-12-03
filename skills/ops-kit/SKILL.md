---
name: ops-kit
description: >-
  Builds or updates a milestone Operations Kit for an app or multi-app ecosystem so humans and
  low-quota / weaker models (AA Index 30-35) can deterministically run, navigate, diagnose, and
  recover systems without guesswork. Generates docs/RUNBOOK.md (Start/Stop/Reset, CLI Navigation
  Guide, Troubleshooting table), stdlib-only Python scripts/doctor.py + .bat/.ps1 shims with
  --json and human diagnostic reports, optional multi-app ECOSYSTEM_GUIDE.md wired to
  ecosystem-registry.json, and optional human-only diagrams in docs/diagrams/. Use at
  project milestones or when a build is complete and ready to operate reliably.
---

# Milestone Operations Kit & Runbook Builder (`ops-kit`)

Use this skill **at the first workable milestone, when a repeatable workflow stabilizes, or at `vX.Y.Z` tags** (not on every routine commit—see the Hybrid Cadence below) so any human or low-context/weaker model (AA 30–35) can operate, verify, and troubleshoot the system reliably.

## Hybrid Cadence (Tests Incremental, Runbooks & Repo Skills Major-Release Driven)
- **During Active Build (Continuous):** Keep unit/integration tests, `--json` CLI flags, `/health` endpoints, `./AGENTS.md` verify commands, `validate-repo.py` anchors, and `docs/DECISIONS_AND_TRAPS.md` traps up to date alongside the code.
- **At Major / Milestone Releases (`vX.Y.Z` Tags or Explicit Request):** Package `docs/RUNBOOK.md`, `scripts/doctor.py` + `doctor.bat`, and extract repeatable repo-specific features, actions, or tasks into dedicated repo scripts (`scripts/`) or repo-local skills (`.agents/skills/<task>/SKILL.md`) rather than bloating `docs/RUNBOOK.md`.

## Core Design Principles
- **Scripts > Prompts:** Copy and customize `%USERPROFILE%\.agent-templates\templates\doctor.py` and `doctor.bat` (Python 3 stdlib only, zero pip deps, deterministic `--json` schema, exit codes `0`/`1`).
- **Weak-Model & Low-Quota Friendly:** Keep every command copy-pasteable, include a **Targeted Test & Smoke Matrix** so weaker models don't guess test filenames, and use `=== CHANGE ONLY THIS BLOCK ===` parameter headers in repeatable task playbooks.
- **Single Source of Truth:** For multi-app ecosystems, read ports, paths, and health endpoints from `%USERPROFILE%\.local\share\ecosystem-registry.json` instead of hardcoding values in multiple files.
- **Durable vs. Temporary Guides:** `docs/RUNBOOK.md`, `ECOSYSTEM_GUIDE.md`, and repeatable weak-model playbooks are **durable** operational docs (keep and maintain across releases). One-off task plans, scratch notes (`TEMP_*.md`), and `HANDOVER.md` are **temporary**—fold durable facts into canonical `docs/` and delete on completion.
- **Human-Only Diagrams:** Keep Mermaid/visual diagrams strictly inside `docs/diagrams/` (e.g., `docs/diagrams/system-map.md`, `docs/diagrams/ecosystem.md`, or `.canvas` when helpful) only when requested, never inside agent-focused runbook sections.

## Step-by-Step Procedure

### 1. Audit What Exists First
- Read the repo's `./AGENTS.md`, `docs/PRODUCT.md`, and `docs/DECISIONS_AND_TRAPS.md` directly.
- Inspect real entrypoints, CLI commands/flags, startup scripts, ports, config files, and log locations.
- If this is a multi-app ecosystem task, also inspect `%USERPROFILE%\.local\share\ecosystem-registry.json` and any existing `server-manager` / launcher scripts.

### 2. Create or Update `docs/RUNBOOK.md` (and `./AGENTS.md` Run & Recover)
- Copy/adapt `%USERPROFILE%\.agent-templates\templates\RUNBOOK.md` -> `docs/RUNBOOK.md`:
  1. **Quickstart Commands:** Exact 1-line Start, Stop, Restart, Health Check (`doctor.bat`), Smoke Test, and Safe Reset commands.
  2. **CLI Navigation Guide:** Compact table of every CLI command/subcommand, key flags (especially `--json`, `--dry-run`, `--status`), and 1-line examples so weaker models can drive the app without reading source code.
  3. **Targeted Test & Smoke Matrix:** Feature/Area -> exact unit/integration test command (`pytest tests/test_x.py -q`) -> 1-line smoke check so weak models verify changes fast without guessing paths.
  4. **Diagnostics & Report Collection:** Where logs live, how to run `doctor.bat --json`, and how to save a diagnostic bundle/report to `%USERPROFILE%\Downloads\` if escalation is needed.
  5. **Common Failures -> Exact Fix Table:** Top 3–8 real failure modes (port in use, dependency offline, stale lock/cache, env var missing) with exact 1-line recovery commands.
  6. **Repeatable Weak-Model Task Playbooks *(When Applicable)*:** For batch/maintenance flows meant for cheap/non-frontier models, use a top `=== CHANGE ONLY THIS BLOCK ===` config header, inline lock/single-writer rules, per-item checkpointing + live ASCII progress, and an exact final verification command.
- Sync the top 4–6 commands into the **Run & Recover** block at the top of root `./AGENTS.md` so even a low-quota model sees them immediately on turn 1.

### 3. Generate Deterministic Diagnostic & Smoke-Test Scripts (`scripts/doctor.py` + `doctor.bat`)
Copy `%USERPROFILE%\.agent-templates\templates\doctor.py` -> `scripts/doctor.py` and `%USERPROFILE%\.agent-templates\templates\doctor.bat` -> `doctor.bat`, then customize the `CONFIG` block for the app:
- **Checks to include (tailor to the app):**
  - Required runtimes/binaries on `PATH` and versions
  - Required config files / env vars / UTF-8 JSON validity
  - Expected local ports / HTTP health endpoints (`127.0.0.1` loopback via `socket` / `urllib.request`)
  - Optional smoke test (`--smoke`) verifying core CLI/API behavior end-to-end
  - Recent error tail from app logs (if present)
- **Output modes:**
  - Default: crisp terminal PASS/WARN/FAIL table with next-step fix hints
  - `--json`: deterministic JSON (`{"status": "ok|degraded|fail", "checks": [...], "timestamp": "..."}`) with exit code `0` (pass) or `1` (fail)
  - `--report`: saves a Markdown diagnostic report to `%USERPROFILE%\Downloads\<Repo Title Case> - Diagnostic Report.md`
- **Windows shim (`doctor.bat`):**
  ```bat
  @echo off
  python "%~dp0scripts\doctor.py" %*
  ```
- Also add thin 1-command `.bat` / `.ps1` wrappers (`start.bat`, `stop.bat`, `reset.bat`) if the app doesn't already have simple launchers. Never use agent daemons (`IsDaemon=true`) for persistent servers.

### 4. Multi-App Ecosystem Guide (When Linking Multiple Apps)
When documenting how multiple apps work together:
- Create/update an **Ecosystem Guide** (`ECOSYSTEM_GUIDE.md`) containing:
  - **App & Service Map Table:** App name, local path, port/URL, start/stop command, health endpoint (synced with `ecosystem-registry.json`).
  - **Startup Order & Dependencies:** Which services must come up first (e.g., local LLM/embedding server -> RAG/backend -> frontend/desktop app).
  - **Cross-App Workflows & Scripts:** Exact commands/scripts that bridge apps (exports, syncs, webhooks, CLI pipes).
  - **Ecosystem Doctor (`scripts/ecosystem-doctor.py`):** Already included in `skills/ops-kit/scripts/ecosystem-doctor.py`—reads `%USERPROFILE%\.local\share\ecosystem-registry.json`, checks every registered service/port/health endpoint, app path, and toolchain with a live ASCII progress bar, and supports `--json` / `--report`.

### 5. Optional Human-Only Diagrams (`docs/diagrams/`)
If the user requests visual diagrams, create or update files inside `docs/diagrams/` (strictly for humans; default to Mermaid `.md`, use `.canvas`/`.svg`/`.png` only when justified, and keep HTML disposable in `Downloads\`):
- A clean `flowchart LR` / `flowchart TB` showing app components or multi-app data/port connections.
- A startup/recovery sequence diagram if startup ordering matters.

### 6. Verify Before Finishing
- Run `doctor.bat` and `doctor.bat --json` to verify exit codes and output.
- Verify all commands in `docs/RUNBOOK.md` and `./AGENTS.md` Run & Recover actually exist and work.
