# ops-kit — Reference Details

### 3. Generate Deterministic Diagnostic & Smoke-Test Scripts (`scripts/doctor.py` + `doctor.bat`)
Copy `%USERPROFILE%\.agent-framework\templates\doctor.py` -> `scripts/doctor.py` and `%USERPROFILE%\.agent-framework\templates\doctor.bat` -> `doctor.bat`, then customize the `CONFIG` block for the app:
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
- Also add thin 1-command `.bat` / `.ps1` wrappers (`start.bat`, `stop.bat`, `reset.bat`) if the app doesn't already have simple launchers. Never use agent-managed background daemons (see `harnesses/<id>.md`) for persistent servers.

### 4. Multi-App Ecosystem Guide (When Linking Multiple Apps)
When documenting how multiple apps work together:
- Create/update an **Ecosystem Guide** (`ECOSYSTEM_GUIDE.md`) containing:
  - **App & Service Map Table:** App name, local path, port/URL, start/stop command, health endpoint (synced with `ecosystem-registry.json`).
  - **Startup Order & Dependencies:** Which services must come up first (e.g., local LLM/embedding server -> RAG/backend -> frontend/desktop app).
  - **Cross-App Workflows & Scripts:** Exact commands/scripts that bridge apps (exports, syncs, webhooks, CLI pipes).
  - **Ecosystem Doctor (`ecosystem_doctor.py`):** Lives in `skills/ecosystem/scripts/ecosystem_doctor.py` — reads `%USERPROFILE%\.local\share\ecosystem-registry.json`, checks every registered service/port/health endpoint, app path, and toolchain with a live ASCII progress bar, and supports `--json` / `--report`.

### 5. Optional Human-Only Diagrams (`docs/diagrams/`)
If the user requests visual diagrams, create or update files inside `docs/diagrams/` (strictly for humans; default to Mermaid `.md`, use `.canvas`/`.svg`/`.png` only when justified, and keep HTML disposable in `Downloads\`):
- A clean `flowchart LR` / `flowchart TB` showing app components or multi-app data/port connections.
- A startup/recovery sequence diagram if startup ordering matters.

### 6. Verify Before Finishing
- Run `doctor.bat` and `doctor.bat --json` to verify exit codes and output.
- Verify all commands in `docs/RUNBOOK.md` and `./AGENTS.md` Run & Recover actually exist and work.
