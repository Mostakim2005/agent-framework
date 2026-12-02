---
name: ecosystem
description: >-
  Discovers and registers local apps, localhost services/ports/MCPs, user-PATH CLI toolchains,
  Python pipeline packages, and offline SharedLibraries assets across ecosystem-registry.json,
  %LOCALAPPDATA%\SharedLibraries\libraries.json, and %USERPROFILE%\.local\bin. Use before
  installing tools, bundling JS/WASM/CSS assets, picking localhost ports, or writing custom
  PDF/OCR/media/app integrations, or when registering a new app, port, or CLI.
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

## 4. Registering New Apps, Ports, or Toolchains
Whenever you create a new local app, assign a service port, or install a reusable CLI toolchain, register it atomically in UTF-8 without BOM:
```powershell
# Register an app or service (quote-safe --field syntax)
python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_tool.py" register --section apps --key myApp --field repo=C:\path\to\repo --field port=8795 --field url=http://127.0.0.1:8795

# Register a CLI toolchain binary
python "%USERPROFILE%\.agent-templates\skills\ecosystem\scripts\ecosystem_tool.py" register --section toolchains --key myCli --value C:\Users\kazir\.local\bin\my-cli.exe
```
*(For `SharedLibraries\libraries.json`, add/update its metadata entry in UTF-8 without BOM.)*
