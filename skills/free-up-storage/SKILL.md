---
name: free-up-storage
description: >-
  Streamlined Windows PC storage audit and safe cleanup workflow ("Free Up Storage" / "FreeUpSpace").
  Use whenever the user asks to free up storage or free up space, clean up C: or E: drive bloat,
  inspect C:\ root clutter (VC_RED.cab, VC_RED.MSI, eula.*.txt, install.res.*.dll, AMD, Temp,
  OneDriveTemp, $SysReset), scan TEMP and cache folders, check Delivery Optimization Cache or
  Windows Update cache (SoftwareDistribution\Download, Windows.old), audit redundant or duplicate
  apps, prune .gemini conversation history, check leftover updater/dev caches, or analyze
  WizTree/storage lists. Filters durable gains from regenerating caches, checks
  LinkType/junctions/hardlinks, cross-references ecosystem-registry.json and running processes,
  uses web search and live API checks for unfamiliar apps, and separates user-space cleanups from
  Administrator PowerShell commands.
---

# Free Up Storage (`free-up-storage`)

Streamlined, verification-first Windows storage audit and cleanup workflow. Reuses local ecosystem context, running process state, external tools (`WizTree`, `Task Manager`, `Revo Uninstaller`), web research, and `.gemini` history rules so deletions are durable and reversible where needed.

## Non-Negotiable Safety Guardrails

1. **Durable Gains Over Instant-Regen Caches:** Exclude caches that refill on the next launch (browser `Cache`/`Code Cache`/`Service Worker`, GPU shader caches like `AMD\DxcCache`, Brave `chrome.7z`, active `node-compile-cache`, `.bun-*.dll`) unless the user explicitly asks for a temporary purge.
2. **Recursive `LinkType` Check (Junctions & Hardlinks):**
   - Always check `LinkType` on the target **and recursively inside directories** before `Remove-Item -Recurse`.
   - Never recurse into NTFS junctions (such as `.codex\skills` or harness skill links); unlink the junction itself (`[System.IO.Directory]::Delete($path, $false)`) or skip it.
   - Verify hardlinks (e.g., Electron `*-updater` `installer.exe` <-> `pending\*.exe`, or hard-linked media across `E:\`) so unique bytes are counted accurately and external targets are never harmed.
3. **24-Hour Recency & Lock Safety:** Never delete files/folders in `AppData\Local\Temp` modified within the last **24 hours**, active executables/installers, or locked files. Never force-kill running servers/apps to unlock a file — skip cleanly and report `LOCKED`.
4. **Ecosystem & Runtime Dependency Check:**
   - Read `%USERPROFILE%\.local\share\ecosystem-registry.json` (`apps`, `toolchains`, `paths`) and `%LOCALAPPDATA%\SharedLibraries` before flagging any binary, cache, or duplicate app as removable.
   - Verify runtime dependencies before removing build toolchains (e.g., confirm `dotnet --list-runtimes` stays separate before uninstalling `.NET SDK` for GitHub-built projects).
5. **No UAC Hangs:** Run only user-space (`HKCU` / `AppData` / user profile) deletions directly. Collect all `HKLM` / `C:\Program Files*` / `DISM` commands into one copy-paste **Administrator PowerShell** block.

## External Tools, History & Research Playbook

Use these resources to avoid guessing before recommending deletions:

| Resource | When & How to Use |
| :--- | :--- |
| **Built-in Read-Only Scanner** | Run `./scripts/scan-storage.ps1` first to measure drive space, `IsAdmin`, `Temp` (>24h vs <24h), `*-updater` caches, dev caches, `.gemini`, duplicate Uninstall entries, and large `Downloads`/`Desktop` files. |
| **WizTree** (`WizTree.exe` / CSV) | When doing whole-drive MFT triage or inspecting a user-supplied WizTree CSV export, focus on oversized folders under `AppData`, `ProgramData`, `Program Files*`, and user dot-folders; ignore `Windows\WinSxS` manual paths. |
| **Task Manager / `Get-Process`** | Inspect live processes before running uninstallers or removing app folders (protects active `Antigravity.exe`, `OpenCode.exe`, `ollama.exe`, `Suwayomi`, etc.). |
| **Uninstall Registry / Revo Uninstaller** | Prefer registered `QuietUninstallString` / `UninstallString` or `Remove-AppxPackage` over raw folder deletion. Suggest **Revo Uninstaller** (already installed) when an `HKLM` uninstaller leaves stubborn registry/ProgramData leftovers. |
| **Web Search & Live Checks** | Use `search_web`, `gh release`, or API probes (`Invoke-RestMethod`) to verify unfamiliar apps, extension parity (e.g., Suwayomi vs. Mangayomi), or bypass footprints (`kcef` vs. `FlareSolverr`/`Byparr`) before recommending a switch. |
| **Chat History & `.gemini` Metadata** | Query `conversation_summaries.db` + `annotations/*.pbtxt` (`pinned:true`) to keep pinned chats, latest `1` per `project_id`, last `N` `outside-of-project` chats, and always protect the **current active conversation ID**. |

## 4-Phase Workflow

### Phase 1: Read-Only Discovery & Taxonomy Match
1. Run `./scripts/scan-storage.ps1` and review `./references/cleanup-taxonomy.md`.
2. Check `ecosystem-registry.json` and running processes (`Get-Process`).
3. If the user provides a file list or WizTree export, verify each target on disk (`Test-Path`, live size, `LinkType`, `LastWriteTime`, `pip cache info` wheels = 0) before classifying it.

### Phase 2: Path B Confirmation Gate (Merged NATO Agenda)
Present one single merged agenda grouped by topic (`ALPHA`, `BRAVO`, `CHARLIE`, ...) so the user decides once:
- **Guaranteed Safe Caches:** `npm-cache`, `pip\cache` (if 0 wheels), `*-updater` installers, `go clean -cache`, `uv cache clean`, `Temp` >24h non-excluded, `C:\Temp`, `C:\AMD`, `C:\` VC++ 2008 leftovers (`VC_RED.*`, `eula.*.txt`, `install.res.*.dll`), `CBS\AC\Temp`, `.part` dead downloads.
- **Windows System Caches (Admin / Storage Sense):** `C:\Windows\Temp`, `C:\Windows\SoftwareDistribution\Download` (Windows Update cache), Delivery Optimization Cache (`Delete-DeliveryOptimizationCache -Force`), `C:\$SysReset`, `C:\OneDriveTemp`, and `C:\Windows.old` (via Storage Sense / Disk Cleanup).
- **Conditional / Dev Toolchains:** `.nuget\packages` & `.NET SDK` / `CodeBlocks` (if builds run on GitHub), `Downloads` installers/duplicates.
- **App Overlaps & Comparisons:** Duplicate installs (e.g., dual `Obsidian`), orphan services, overlapping utilities (e.g., `PDF-XChange` vs. `PDF Annotator` — explain intersections, differences, and free OSS alternatives).
- **`.gemini` & Vault Pruning:** Show exact kept vs. marked-for-deletion counts/MB (pinned + latest 1/project + last N normal chats; vault `.freebuff` rehearsal snapshots or unused plugin folders).
- **Admin-Required (`HKLM`) & Excluded/Blocklisted Items:** Flag clearly upfront.

### Phase 3: Safe Execution (User-Space First + Admin Block)
1. Measure `C:` free bytes before execution.
2. Execute approved user-space (`HKCU` / `AppData`) cleanups with recursive `LinkType` checks and 30–45s uninstaller timeouts.
3. For any `HKLM` / `Program Files` / `DISM` item, print one clean **Administrator PowerShell** command block and wait for the user to run it.

### Phase 4: Post-Cleanup Verification & Registry Sync
1. Verify `C:` free GB before vs. after and output a per-item table (`DELETED` / `UNINSTALLED` / `SKIPPED` / `LOCKED` / `NEEDS ADMIN` + exact MB freed).
2. Run tool checks where applicable (`pip cache info`, `dotnet --list-runtimes`, remaining `npm-cache` size).
3. If a duplicate app path changed (e.g., removing system-wide `Obsidian` in favor of per-user `AppData`), update `%USERPROFILE%\.local\share\ecosystem-registry.json` in **UTF-8 without BOM**.
