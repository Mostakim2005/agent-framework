# Operations Runbook & CLI Guide (`RUNBOOK.md`)
Milestone operations guide so humans and low-quota / weaker models can run, navigate, diagnose, and recover this app deterministically. *(Update at milestones or CLI/port changes — not on every routine commit.)*

## 1. Quickstart Commands
* **Start:** `.\start.bat`
* **Stop:** `.\stop.bat`
* **Health Check (Human):** `.\doctor.bat`
* **Health Check (JSON):** `.\doctor.bat --json`
* **Smoke Test:** `.\doctor.bat --smoke`
* **Safe Reset:** `[command to clear cache/lockfile safely without losing user data]`

## 2. CLI Navigation Guide
*(Compact reference for driving the app without GUI clicks.)*

| Command | Purpose | Key Flags | Example |
| :--- | :--- | :--- | :--- |
| `app status` | Check service/app health | `--json` | `app status --json` |
| `app run` | Execute primary workflow | `--dry-run`, `--input` | `app run --input data.json --dry-run` |

## 3. Targeted Test & Smoke Matrix
*(Exact per-feature tests and 1-line smoke checks so weaker models verify changes without guessing filenames or running slow full suites needlessly.)*

| Feature / Area | Targeted Unit or Integration Test | 1-Line Smoke Check |
| :--- | :--- | :--- |
| Core Service / API | `[e.g., pytest tests/test_server.py -q]` | `[e.g., .\doctor.bat --smoke]` |
| Primary Workflow | `[e.g., pytest tests/test_workflow.py -q]` | `[e.g., app run --dry-run --json]` |

## 4. Diagnostics & Logs
* **Diagnostic Report:** Run `.\doctor.bat --report` to save a Markdown report to `%USERPROFILE%\Downloads\`.
* **Log Locations:** `[path/to/logs]`
* **Config / State Locations:** `[path/to/config.json]`

## 5. Common Failures & Exact Fixes

| Symptom / Error | Likely Cause | Exact Fix |
| :--- | :--- | :--- |
| Port already in use | Previous instance still running | Run `.\stop.bat` then `.\start.bat` |
| Health check fails (`connection refused`) | Required background service offline | Start dependency via `ServerManager.exe` or `.\start.bat` |
| Corrupted cache / stale lock | Interrupted run | Run safe reset command above, then `.\doctor.bat` |

## 6. Repeatable Weak-Model Task Playbooks *(Optional)*
*(Add copy-paste playbooks for batch/maintenance tasks meant to be executed by non-frontier models. Keep all tunable inputs in a top `=== CHANGE ONLY THIS BLOCK ===` section, state lock/single-writer rules inline, checkpoint per item with an ASCII progress line, and end with an exact verification command.)*

```text
=== CHANGE ONLY THIS BLOCK ===
BATCH_SIZE = 5
DRY_RUN = true
=== END EDIT BLOCK ===

1. Pre-check lock/service state (e.g., stop background writer if single-writer DB).
2. Process items one at a time, committing per item and printing `[####------] X/N | item`.
3. Verify output with: `.\doctor.bat --smoke --json`.
```
