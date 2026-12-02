# Operations Runbook & CLI Guide (`RUNBOOK.md`)
Milestone operations guide so humans and low-quota / weaker models can run, navigate, diagnose, and recover this app deterministically. *(Update at milestones — not on every routine commit.)*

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

## 3. Diagnostics & Logs
* **Diagnostic Report:** Run `.\doctor.bat --report` to save a Markdown report to `%USERPROFILE%\Downloads\`.
* **Log Locations:** `[path/to/logs]`
* **Config / State Locations:** `[path/to/config.json]`

## 4. Common Failures & Exact Fixes

| Symptom / Error | Likely Cause | Exact Fix |
| :--- | :--- | :--- |
| Port already in use | Previous instance still running | Run `.\stop.bat` then `.\start.bat` |
| Health check fails (`connection refused`) | Required background service offline | Start dependency via `ServerManager.exe` or `.\start.bat` |
| Corrupted cache / stale lock | Interrupted run | Run safe reset command above, then `.\doctor.bat` |
