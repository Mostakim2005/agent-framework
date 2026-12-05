---
name: ecosystem
description: >-
  Use BEFORE installing tools, bundling JS/WASM/CSS assets, picking localhost ports, or writing
  custom PDF/OCR/media/app integrations, and whenever registering a new durable app, port, CLI,
  or SharedLibrary. Searches and updates ecosystem-registry.json, %LOCALAPPDATA%\SharedLibraries,
  and %USERPROFILE%\.local\bin. Do NOT use for throwaway scratch scripts.
---

# Local Ecosystem Discovery & Registration Skill (`ecosystem`)

Prevents reinventing wheels, duplicating binaries/assets, or colliding on localhost ports by checking what is already installed on the user's machine in one lightweight command.

## 1. Quick Lookup (Use Before Installing, Bundling, or Choosing Ports)
Run `ecosystem_tool.py` (Python 3 stdlib only — saves reading ~700 lines of JSON on every lookup):
```powershell
# Search across apps, services, toolchains, pythonPackages, SharedLibraries, and .local\bin
python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_tool.py" search <keyword>

# Machine-readable JSON output
python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_tool.py" search <keyword> --json

# Check all occupied localhost ports before picking a new port
python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_tool.py" ports
```
*(In other skill roots, resolve `scripts/ecosystem_tool.py` relative to this `SKILL.md`.)*

## 2. What Lives Where (Single Source of Truth)
- **`%USERPROFILE%\.local\share\ecosystem-registry.json`:** Registered local `apps` (paths, CLIs, URI schemes, ports), `services` (HTTP/MCP endpoints), `toolchains` (`ffmpeg`, `qpdf`, `magick`, `pandoc`, `typst`, `lit`, `markitdown`, `cli-anything-*`, `rclone`, `kopia`), `pythonPackages`, and `contract` (`ECOSYSTEM_INTEGRATION_CONTRACT.md`).
- **`%LOCALAPPDATA%\SharedLibraries\libraries.json`:** Reusable offline JS/WASM/CSS/media-mapping assets (`katex`, `pdfjs`, `tesseract`, `3dmol`, `nerdamer`, `d3`, `alpinejs`, `vue`, `marked`, `m3-tokens`, `lucide`, etc.).
- **`%USERPROFILE%\.local\bin`:** User-PATH CLI executables and `.cmd` shims (`server-manager`, `cloud-manager`, `lit`, `markitdown`, `sacad`, `cli-anything-*`, etc.).

## 3. Reuse & Integration Rules
1. **Prefer Existing Tools & Libraries:** If a registered CLI, service/MCP, Python package, or `SharedLibraries` asset already covers >=80% of the need, reuse or bridge it instead of installing a duplicate or writing from scratch.
2. **Consult the Integration Contract:** When linking multiple local apps (Obsidian, Anki, DeepTutor, RAG Manager, Cloud Manager, etc.), read the `contract` file listed in `ecosystem-registry.json` (`ECOSYSTEM_INTEGRATION_CONTRACT.md`) for shared URI/HTTP/MCP conventions.
3. **Never Hardcode Occupied Ports:** Run `ecosystem_tool.py ports` before assigning a new localhost port.
4. **Productizable Interop Standard:** Keep app cores speaking open standards (OpenAPI 3.1 `/openapi.json` + `/health`, MCP, `--json` CLI) and isolate personal local paths (vault names, local bridge/TTS endpoints) into configurable adapters so apps remain shippable to any user.

## 4. Registering New Apps, Ports, Toolchains, or SharedLibraries
Automatically register any **new durable/reusable** app, service/port, CLI toolchain, or `%LOCALAPPDATA%\SharedLibraries` asset via `ecosystem_tool.py` in UTF-8 without BOM (skip throwaway scratch scripts or temporary test servers):
```powershell
# Register an app or service (quote-safe --field syntax; checks for port collisions)
python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_tool.py" register --section apps --key myApp --field repo=C:\path\to\repo --field port=8795 --field url=http://127.0.0.1:8795

# Register a CLI toolchain binary
python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_tool.py" register --section toolchains --key myCli --value "%USERPROFILE%\.local\bin\my-cli.exe"

# Register a SharedLibraries asset in %LOCALAPPDATA%\SharedLibraries\libraries.json
python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_tool.py" register --target libraries --key my-lib --field name="My Lib" --field version=1.0.0 --field category="Utilities" --field sharedPath="%LOCALAPPDATA%\SharedLibraries\my-lib\my-lib.min.js"
```

## 5. Cross-Harness MCP Sync, Service Startup & Fallback
- **Sync Core Dev & Ecosystem MCPs:** Run `sync_mcps.py` (reads local Bearer tokens from `ecosystem-secrets.json` at runtime without writing secrets into `.agent-templates`; wires `obsidian-agent-manager`, `rag-manager`, and `cloud-manager` through the lazy-booting `stdio` proxy `ecosystem_mcp_proxy.py` so `initialize`/`tools/list` answer from `%LOCALAPPDATA%\ServerManager\mcp-tool-cache\` and only wake the backend on the first live `tools/call` — pass `--direct-http` if direct `serverUrl` entries are ever needed):
  ```powershell
  python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\sync_mcps.py" --wire-ecosystem --clean-dead
  ```
- **Start Any Closed Service / Server On Demand (Never Fail Because Service/App Was Offline):**
  - **General Rule:** If *any* required local service or server (`ragManager`, `cloudManager`, `deepTutor`, `paradeeTts`, `ollama`, `databaseManager`, etc.) is offline, inspect IDs with `server-manager status --json`, start it via `server-manager start <service-id>`, and poll its `/health` endpoint until ready before running the task. If you started a service solely as a temporary dependency for that task (and it was stopped beforehand), stop it cleanly (`server-manager stop <service-id>`) when done.
  - `ragManager` (`:27130`): `server-manager start reg-ragmanager` (CLI fallback: `uv run rag-manager ...`)
  - `cloudManager` (`:59432`): `server-manager start reg-cloudmanager` (CLI fallback: `cloud-manager ...`)
  - `ollama` (`:11434`): `server-manager start reg-ollama` (required for vector embeddings)
  - `obsidianAgentManager` (`:27125`) & any app/CLI/MCP needing Obsidian: check `http://127.0.0.1:27125/health`; if offline, launch Obsidian and wait for the bridge via `python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_common.py" ensure-obsidian --json` (reads default vault from `ecosystem-registry.json`; preferred over `server-manager start`, which closes spawned GUI pipes when the Server Manager daemon is offline). If the session's MCP client cached the dead connection before Obsidian started, immediately continue via `cli-anything-obsidian --api-key <token>` or authenticated loopback HTTP (`http://127.0.0.1:27125` with `tokens.obsidianAgentManager` from `%USERPROFILE%\.local\share\ecosystem-secrets.json`).
- **Audit MCPs, Contracts & GitNexus Readiness:** Run `python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_doctor.py"` (or `--contract --json` to verify modular `PC Manager/contracts/`, zero port collisions, and active initiatives).
