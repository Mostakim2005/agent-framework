# Windows Storage Cleanup Taxonomy (`cleanup-taxonomy.md`)

Reference classification learned from live Windows audits. Always verify target sizes, `LinkType`, and `ecosystem-registry.json` on disk before acting.

## Tier 1: Durable Safe Targets (High Confidence)

| Category | Path / Command | Notes & Safety Checks |
| :--- | :--- | :--- |
| **Electron `*-updater` Caches** | `%LOCALAPPDATA%\*-updater` | Often hold duplicate `installer.exe` + setup `.exe` (`HardLink` inside the same folder). Verify any `HardLink` targets stay inside the `*-updater` folder before deleting. |
| **npm Cache** | `npm cache clean --force` + `%LOCALAPPDATA%\npm-cache\_npx` | `npm cache clean` does not remove `_npx`; remove `_npx` separately after checking `LinkType`. |
| **pip HTTP Cache** | `pip cache info` -> `pip cache purge` | Confirm `Locally built wheels size: 0 bytes` first so custom-compiled wheels are not lost. |
| **Go Build Cache** | `go clean -cache` (`%LOCALAPPDATA%\go-build`) | Safe to clear; keeps the `go.exe` binary intact. |
| **uv Package Cache** | `uv cache clean` | Use the CLI rather than deleting `AppData\Local\uv` or `AppData\Roaming\uv` directly (which may hold `uv tool` envs). |
| **Aborted Downloads** | `.gradle\wrapper\dists\**\*.part`, incomplete installer `.tmp` | Only delete incomplete `.part`/`.tmp` files, never completed wrapper dists. |
| **Selective User `Temp`** | `%LOCALAPPDATA%\Temp` (>24h old) | Exclude `<24h` files, active executables/installers, `node-compile-cache`, `.bun-*.dll`, and active app folders. |
| **Windows CBS App Temp** | `%LOCALAPPDATA%\Packages\MicrosoftWindows.Client.CBS_*\AC\Temp` | Delete old `.tmp` files only; skip locked files and keep parent `Temp\` folder. |
| **Stale Setup Archives / One-Off Tools** | e.g., `.stacher\ffmpeg.zip` (when `ffmpeg.exe` already extracted), `AppData\Local\winutil` | Confirm binary already exists outside the archive before deleting `.zip`. |
| **`C:\` Root Installer Leftovers** | `VC_RED.cab`, `VC_RED.MSI`, `vcredist.bmp`, `install.exe`, `install.ini`, `globdata.ini`, `eula.*.txt`, `install.res.*.dll`, `C:\AMD`, `C:\Temp`, `C:\Install.log`, `C:\csb.log` | Left behind by VC++ 2008 Redistributable / driver installers. Deleting them does not uninstall runtimes or drivers. Most root files and `C:\AMD` require Admin PowerShell. |
| **Windows Update & Delivery Optimization** | `C:\Windows\SoftwareDistribution\Download`, Delivery Optimization Cache (`Delete-DeliveryOptimizationCache -Force`), `C:\Windows\Temp`, `C:\$SysReset`, `C:\OneDriveTemp`, `C:\Windows.old` | Check `DoSvc` status & `Get-DeliveryOptimizationPerfSnapThisMonth`. Stop `wuauserv` before clearing `SoftwareDistribution\Download` (Admin), or clear via **Settings → System → Storage → Temporary files**. |

## Tier 2: Conditional Targets (Confirm User Workflow First)

- **NuGet & Local Build SDKs (`.nuget\packages`, `.NET SDK`, `CodeBlocks`, `VS Build Tools`):** Safe to remove if builds run on GitHub Actions; verify `dotnet --list-runtimes` keeps `.NET Runtime` / `.NET Desktop Runtime` separate for running apps.
- **Suwayomi (`AppData\Local\Tachidesk`):** `Suwayomi-Server` stores live library data (`database.mv.db`, `extensions/`, `server.conf`) inside `Tachidesk\`. Only `cache\kcef` is immediately safe; `bin\kcef` (`~546 MB`) re-downloads unless `server.kcefEnabled = false` (or a replacement FlareSolverr shim is tested first).
- **`.gemini\antigravity` History:**
  - Safe orphan: `.gemini\antigravity-ide` if `Antigravity IDE` was uninstalled.
  - Safe micro-caches: `cache/`, `conversation_summaries.db.bak`, old non-doc large binaries inside `brain/` (`.xapk`, `.apk`, `.csv`).
  - Prune `brain/` and `conversations/` using `annotations/*.pbtxt` (`pinned:true`) + `conversation_summaries.db` (latest `1` per `project_id`, last `N` `outside-of-project`, always keep active conversation ID).
- **Obsidian Vault Leftovers:** Remove `.freebuff` rehearsal snapshots or unused plugin caches only after confirming with the user; never touch vault `.md` notes or `Attachments/`.
- **Overlapping Apps:** Check duplicate installs (e.g., per-machine vs. per-user `Obsidian`), orphan companion services (e.g., `BlueStacks Services` without BlueStacks), and functional overlaps (`PDF-XChange` vs. `PDF Annotator` vs. `Xournal++`/`PDFgear`).

## Tier 3: Excluded as Temporary Gain (Refill Immediately)

- Browser caches (`Edge`/`Brave` `Cache`, `Code Cache`, `Service Worker`, `component_crx_cache`) and Electron app caches (`Steam\htmlcache`, `Riot Client\Cache`, `Antigravity\Code Cache`).
- Brave `Installer\chrome.7z` (re-downloaded on next Brave update).
- GPU shader caches (`AMD\DxcCache`, `NVIDIA` shader caches) and runtime temp (`node-compile-cache`, `.bun-*.dll`).

## Tier 4: Hard Blocklist (Never Touch Automatically)

- `Edge\User Data` (`Default\File System\`, `IndexedDB`, `Extensions`) — user downloads/site data (e.g., MEGA files) must be cleared manually inside Edge settings.
- `Documents\Agentic Harness\RAG Manager\cache\` and `%LOCALAPPDATA%\SharedLibraries\`.
- Active IDE/app runtimes (`Antigravity`, `.gemini\config`, `.gemini\bin`, `.gemini\antigravity\skills`, `.gemini\antigravity\mcp`).
- `C:\Windows\WinSxS\` manual deletion (use elevated `DISM /Online /Cleanup-Image /StartComponentCleanup` without `/ResetBase` only if requested).
- `C:\Windows\Installer\`, `C:\pagefile.sys`, `C:\swapfile.sys`, `C:\ProgramData\Package Cache\`.
- Hard-linked media libraries across drives (`E:\Courses`, `E:\Videos`) and Recycle Bin.
- Installed games unless explicitly requested by the user.
