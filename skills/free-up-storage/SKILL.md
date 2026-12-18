---
name: free-up-storage
description: >-
  Use whenever the user asks to free up storage/space, clean up C: or E: drive bloat, inspect
  C:\ root clutter, scan TEMP/Windows Update/Delivery Optimization/dev caches, audit duplicate
  apps, prune .gemini history, or analyze WizTree lists. Filters durable gains from regenerating
  caches, protects LSPs/Ollama/CLI-Proxy/.dsh/.android, checks junctions/hardlinks and
  ecosystem-registry.json, auto-generates Admin PowerShell blocks, and routes confirmation
  through interactive-gate. Do NOT use for deleting tracked git files or Obsidian
  vault deduplication (use markdown-organizer).
---

# Free Up Storage (`free-up-storage`)

Verification-first Windows storage audit and cleanup workflow using local ecosystem context, live processes, `WizTree`, uninstallers, and `.gemini` history rules so deletions are durable and safe.

## Non-Negotiable Safety Guardrails

1. **Durable Gains Only:** Exclude instant-regen caches (browser `Cache`/`Code Cache`/`Service Worker`, GPU shader caches like `AMD\DxcCache`, Brave `chrome.7z`, active `node-compile-cache`, `.bun-*.dll`) unless explicitly requested.
2. **Recursive `LinkType` Check:** Check `LinkType` on every target and recursively inside directories before `Remove-Item -Recurse`. Never recurse into NTFS junctions (unlink via `[System.IO.Directory]::Delete($path, $false)` or skip). Count hardlinked files (e.g., `*-updater`, `E:\` media) by unique bytes.
3. **24-Hour Recency & Lock Safety:** Never delete `AppData\Local\Temp` entries `< 24h` old, active installers, or locked files. Never force-kill running apps/servers — skip and report `LOCKED`.
4. **Hard Blocklist (Protected Ecosystem & Runtimes):**
   - Check `%USERPROFILE%\.local\share\ecosystem-registry.json` and `%LOCALAPPDATA%\SharedLibraries` first.
   - **Never delete:** `.serena\language_servers`, `.ollama` & `Local\Programs\Ollama`, `.cli-hub`, `.cli-proxy-api`, `.dsh`, `.android` (`*.jks`, `adbkey*`, `android-cli`; only `.android\cache` is safe), and `.stacher` (live `ffmpeg`/`ffprobe`/`yt-dlp`/`deno`, `storage/`, `subscriptions/`; only stale extracted archives).
   - Keep `.NET` runtimes (`dotnet --list-runtimes`) separate from `.NET SDK`, and preserve `pip\cache\wheels\` if `pip cache info` reports locally built wheels `> 0`.
5. **No UAC Hangs + Admin PowerShell Block:** Run user-space (`HKCU`/`AppData`) cleanups directly. For `HKLM`/`C:\Windows\*`/`C:\Program Files*`/`DISM`/`C:\$WinREAgent` (`RebootPending=False` only)/`WizTree` MFT items when `IsAdmin=False`, emit one copy-paste **Administrator PowerShell** block.

## External Tools & Playbook

- **Built-in Scanner (`./scripts/scan-storage.ps1`):** Measures drives, `IsAdmin`, WizTree, `Temp` (>24h vs <24h), `*-updater` & `app-*` leftovers, dev caches, `%USERPROFILE%` dot-folders, `.gemini` prune estimate (resolving real Python, skipping Store `python.exe` stub), extra Windows/app targets, `E:\`, and emits the Admin block.
- **WizTree (`WizTree64.exe`):** Reads NTFS MFT (`"C:\" /export="..." /admin=1 /exportfiles=0 /sortby=2`) when deeper triage is needed; never delete without `LinkType`/blocklist checks.
- **Uninstallers (`Get-Process` + Registry):** Prefer `QuietUninstallString`/`UninstallString` or `Remove-AppxPackage` over raw folder deletion; suggest Revo Uninstaller for stubborn `HKLM` leftovers.
- **`.gemini` History:** Query `conversation_summaries.db` + `annotations/*.pbtxt` (`pinned:true`) to keep pinned chats, latest `1` per `project_id`, last `N` `outside-of-project`, and the **active conversation ID**.

## 4-Phase Workflow

### Phase 1: Read-Only Discovery & Taxonomy Match
1. Run `./scripts/scan-storage.ps1` (optionally `-WizTreeCsv <path>`) and read `./references/cleanup-taxonomy.md`.
2. Verify `ecosystem-registry.json`, `Get-Process`, `pip cache info`, `git ls-files` (for repo subfolders), and `LinkType`.
3. Verify any `Downloads` or `WizTree` candidates on disk (`Test-Path`, live size, `LastWriteTime`) before classifying.

### Phase 2: Mandatory Interactive Gate (`interactive-gate`)
1. **Decision Summary Table (Required Above Gate):** Present a compact table listing every selectable option with: **Option / Target**, **Size (MB/GB)**, **Gain Type** (`Sustainable` / `Temporary — refills` / `Conditional`), **Safety** (`Safe Delete` / `Confirm First` / `Needs Admin` / `Protected — Skip`), and **Notes / Impact**.
2. **Same-Turn Interactive Picker (`ask_question` / Structured Picker):** Route through `skills/interactive-gate/SKILL.md` and emit the host's structured multi-select picker in the **same turn** with 1-to-1 matching options, embedding `[Size | Gain Type | Safety]` inline in each option label (e.g., `[~396 MB | Sustainable | Safe Delete]`) so the user can choose directly without scrolling. Never end Phase 2 with text-only options when the host provides a structured picker (`structured_question: true`).
3. **Large Items & Fallback:** Never auto-bundle any single file/folder **`> 1 GB`** (even `npm-cache`, backups, downloads, or games) — list each `> 1 GB` item as its own selectable option. When no structured picker exists, fall back to NATO codewords (`ALPHA`–`FOXTROT`).

### Phase 3: Safe Execution (User-Space First + Admin Block)
1. Measure `C:` free bytes before execution.
2. Run approved user-space cleanups with recursive `LinkType` checks. For `/S` quiet uninstallers, enforce a 30–45s timeout and allow a 15–20s child-process grace check (`Get-Process`) before sweeping leftover `data/` dirs.
3. Print the copy-paste **Administrator PowerShell** block for approved elevated targets.

### Phase 4: Post-Cleanup Verification & Registry Sync
1. Report `C:` free GB before vs. after and a per-item table (`DELETED` / `UNINSTALLED` / `SKIPPED` / `LOCKED` / `NEEDS ADMIN` + exact MB freed).
2. Run tool checks (`pip cache info`, `dotnet --list-runtimes`, remaining `npm-cache`/`uv` sizes, `uv tool list`).
3. Update `%USERPROFILE%\.local\share\ecosystem-registry.json` (UTF-8 without BOM) only if a registered app path changed.
