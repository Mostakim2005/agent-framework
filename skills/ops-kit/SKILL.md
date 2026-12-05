---
name: ops-kit
description: >-
  Use at project milestones, vX.Y.Z releases, or when an app/multi-app ecosystem is ready to
  operate reliably for humans and weaker models (AA Index 30-35). Generates durable docs/RUNBOOK.md,
  stdlib-only scripts/doctor.py + doctor.bat (--json/--report), optional ECOSYSTEM_GUIDE.md wired
  to ecosystem-registry.json, and optional human-only docs/diagrams/. Do NOT use on routine
  mid-cycle commits or for local service/MCP registry checks (use ecosystem).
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

### 3–6. Diagnostic Script (`doctor.py`), Ecosystem Guide, Diagrams & Verification
See [references/ops-checklists.md](references/ops-checklists.md) for the full `doctor.py` + `doctor.bat` customization spec, `ECOSYSTEM_GUIDE.md` structure, optional `docs/diagrams/` rules, and verification checklist.
