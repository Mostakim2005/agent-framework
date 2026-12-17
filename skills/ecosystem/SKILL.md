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
python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\ecosystem_tool.py" search <keyword>

# Machine-readable JSON output
python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\ecosystem_tool.py" search <keyword> --json

# Check all occupied localhost ports before picking a new port
python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\ecosystem_tool.py" ports
```
*(In other skill roots, resolve `scripts/ecosystem_tool.py` relative to this `SKILL.md`.)*

## 2. What Lives Where (Single Source of Truth)
- **`%USERPROFILE%\.local\share\ecosystem-registry.json`:** Registered local `apps` (paths, CLIs, URI schemes, ports), `services` (HTTP/MCP endpoints), `toolchains` (`ffmpeg`, `ffprobe`, `yt-dlp`, `deno`, `qpdf`, `magick`, `pandoc`, `typst`, `lit`, `markitdown`, `cli-anything-*`, `rclone`, `kopia`), `pythonPackages`, and `contract` (`ECOSYSTEM_INTEGRATION_CONTRACT.md`).
- **`%LOCALAPPDATA%\SharedLibraries\libraries.json`:** Reusable offline JS/WASM/CSS/media-mapping assets and standalone CLI toolchains (`katex`, `pdfjs`, `tesseract`, `3dmol`, `nerdamer`, `d3`, `alpinejs`, `vue`, `marked`, `m3-tokens`, `lucide`, `qpdf-cli`, `imagemagick-cli`, `ffmpeg-cli`, `ffprobe-cli`, `yt-dlp-cli`, `deno-cli`).
- **`%USERPROFILE%\.local\bin`:** User-PATH CLI executables and `.cmd` shims (`server-manager`, `cloud-manager`, `lit`, `markitdown`, `sacad`, `cli-anything-*`, etc.).

## 3. Reuse & Integration Rules
1. **Prefer Existing Tools & Libraries:** If a registered CLI, service/MCP, Python package, or `SharedLibraries` asset already covers >=80% of the need, reuse or bridge it instead of installing a duplicate or writing from scratch. When competing tools or a new runtime install require a user choice, confirm via `skills/interactive-gate/SKILL.md`.
2. **Consult the Integration Contract:** When linking multiple local apps (Obsidian, Anki, DeepTutor, RAG Manager, Cloud Manager, etc.), read the `contract` file listed in `ecosystem-registry.json` (`ECOSYSTEM_INTEGRATION_CONTRACT.md`) for shared URI/HTTP/MCP conventions.
3. **Never Hardcode Occupied Ports:** Run `ecosystem_tool.py ports` before assigning a new localhost port.
4. **Productizable Interop Standard:** Keep app cores speaking open standards (OpenAPI 3.1 `/openapi.json` + `/health`, MCP, `--json` CLI) and isolate personal local paths (vault names, local bridge/TTS endpoints) into configurable adapters so apps remain shippable to any user.

## 4. Registering New Apps, Ports, Toolchains, or SharedLibraries
Automatically register any **new durable/reusable** app, service/port, CLI toolchain, or `%LOCALAPPDATA%\SharedLibraries` asset via `ecosystem_tool.py` in UTF-8 without BOM (skip throwaway scratch scripts or temporary test servers):
```powershell
# Register an app or service (quote-safe --field syntax; checks for port collisions)
python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\ecosystem_tool.py" register --section apps --key myApp --field repo=C:\path\to\repo --field port=8795 --field url=http://127.0.0.1:8795

# Register a CLI toolchain binary
python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\ecosystem_tool.py" register --section toolchains --key myCli --value "%USERPROFILE%\.local\bin\my-cli.exe"

# Register a SharedLibraries asset in %LOCALAPPDATA%\SharedLibraries\libraries.json
python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\ecosystem_tool.py" register --target libraries --key my-lib --field name="My Lib" --field version=1.0.0 --field category="Utilities" --field sharedPath="%LOCALAPPDATA%\SharedLibraries\my-lib\my-lib.min.js"
```
- **Cross-Project Promotion & Template Judgment:** Whenever adding or updating a library, PBR/glTF asset pack, shader, or starter scaffold in any project, automatically judge whether it has cross-project ROI (reusable across games, educational animations, or STEM/physics/chemistry/math/EE simulations). If yes, mirror/register it in `%LOCALAPPDATA%\SharedLibraries\libraries.json` (and `ecosystem-registry.json` for CLIs/apps) and judge whether a minimal reusable starter template should also be added so future projects benefit immediately.

## 5. Cross-Harness MCP Sync, Service Startup & Fallback
- **Sync Core Dev & Ecosystem MCPs:** Run `python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\sync_mcps.py" --wire-ecosystem --clean-dead` (reads Bearer tokens from `ecosystem-secrets.json` and wires `obsidian-agent-manager`, `rag-manager`, and `cloud-manager` via `ecosystem_mcp_proxy.py` so `initialize`/`tools/list` answer from cache and only wake on live `tools/call`; pass `--direct-http` if direct URLs are needed).
- **Start Any Closed Service / Server On Demand:**
  - **General Rule:** If any required local service or server (`ragManager`, `cloudManager`, `deepTutor`, `paradeeTts`, `ollama`, `databaseManager`, etc.) is offline, inspect IDs with `server-manager status --json`, run `server-manager start <service-id>`, and poll `/health` until ready. If started solely as a temporary task dependency (and stopped beforehand), run `server-manager stop <service-id>` when done.
  - `ragManager` (`:27130`): `server-manager start reg-ragmanager` (`uv run rag-manager ...` CLI fallback)
  - `cloudManager` (`:59432`): `server-manager start reg-cloudmanager` (`cloud-manager ...` CLI fallback)
  - `ollama` (`:11434`): `server-manager start reg-ollama`
  - `obsidianAgentManager` (`:27125`): check `http://127.0.0.1:27125/health`; if offline, run `python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\ecosystem_common.py" ensure-obsidian --json`. If the MCP client cached a dead connection, continue via `cli-anything-obsidian --api-key <token>` or loopback HTTP (`ecosystem-secrets.json -> tokens.obsidianAgentManager`).
- **Audit MCPs, Contracts & Readiness:** Run `python "%USERPROFILE%\.agent-framework\skills\ecosystem\scripts\ecosystem_doctor.py" --contract --json`.

## Ownership Boundary
- **Owns:** `ecosystem-registry.json`, `%LOCALAPPDATA%\SharedLibraries`, localhost port allocation, `PC Manager/contracts/`, cross-repo initiatives, `projectTypes` bindings (`inventory/project-types.json`), and contract drift validation (`ecosystem_doctor.py --contract`).
- **Stable Type/ID Binding:** Always bind project-specific skills and cross-repo configs to stable generic `projectTypes` and camelCase registry IDs (never mutable project display names).
- **Delegates:** Code-to-doc and doc-to-doc edits belong to `repo-sync`; GitNexus/Serena code intelligence belongs to `code-intel`.
