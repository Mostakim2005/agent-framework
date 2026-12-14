# Windows Storage Cleanup Taxonomy (`cleanup-taxonomy.md`)

Reference classification learned from live Windows audits. Always verify target sizes, `LinkType`, `Get-Process`, and `ecosystem-registry.json` on disk before acting.

## Tier 1: Durable Safe Targets (High Confidence)

| Category | Path / Command | Notes & Safety Checks |
| :--- | :--- | :--- |
| **Electron `*-updater` Caches** | `%LOCALAPPDATA%\*-updater` | Often hold duplicate `installer.exe` + setup `.exe` (`HardLink` inside the same folder). Verify `fsutil hardlink list` / `LinkType` stays inside `*-updater` before deleting. |
| **Multi-Version App Leftovers** | `%LOCALAPPDATA%\Google\Gemini\app-*`, empty `Local\Programs\*` | Only delete older `app-<old>` folders when a newer `app-<new>` is confirmed active via Uninstall registry / `.exe` version, plus 0-byte orphan folders. |
| **npm Cache** | `npm cache clean --force` + `%LOCALAPPDATA%\npm-cache\_npx` | `npm cache clean` does not remove `_npx`; remove `_npx` separately after checking `LinkType`. Keep `AppData\Roaming\npm` global tools intact. |
| **pip HTTP Cache** | `pip cache info` -> `pip cache purge` (or `http`/`http-v2` only) | Confirm `Locally built wheels size: 0 bytes` before `pip cache purge`. If `wheels > 0`, delete only `http` / `http-v2` so custom-compiled wheels are preserved. |
| **Go Build Cache** | `go clean -cache` (`%LOCALAPPDATA%\go-build`) | Safe to clear; keeps the `go.exe` binary intact. |
| **uv Package Cache** | `uv cache clean` | Use the CLI rather than deleting `AppData\Local\uv` or `AppData\Roaming\uv` directly (which hold `uv tool` envs). |
| **Aborted Downloads** | `.gradle\wrapper\dists\**\*.part`, incomplete installer `.tmp` | Only delete incomplete `.part`/`.tmp` files, never completed wrapper dists unless user builds on CI. |
| **Selective User `Temp` & Diagnostics** | `%LOCALAPPDATA%\Temp` (>24h), `Local\CrashDumps`, `Local\Microsoft\Windows\WER` | Exclude `<24h` files, active executables/installers, `node-compile-cache`, `.bun-*.dll`, and active app folders. |
| **App Updater & Setup Leftovers** | `Microsoft\PowerToys\Updates`, `Google\GoogleUpdater\crx_cache` | Leftover installer binaries / cached setup packages. Verify `LinkType` and active update processes first. |
| **Windows CBS App Temp** | `%LOCALAPPDATA%\Packages\MicrosoftWindows.Client.CBS_*\AC\Temp` | Delete old `.tmp` files only; skip locked files and keep parent `Temp\` folder. |
| **Stale Setup Archives / Unpacked Leftovers** | e.g., `.stacher\ffmpeg.zip` or `.stacher\ffmpeg-master-*`, `AppData\Local\winutil` | Confirm live `ffmpeg.exe`/`ffprobe.exe` already exist outside the archive/folder before deleting. Never delete `~/.stacher/*.exe` or `storage/`/`subscriptions/`. |
| **`C:\` Root Installer Leftovers** | `VC_RED.cab`, `VC_RED.MSI`, `vcredist.bmp`, `install.exe`, `install.ini`, `globdata.ini`, `eula.*.txt`, `install.res.*.dll`, `C:\AMD`, `C:\Temp`, `C:\Install.log`, `C:\csb.log` | Left behind by VC++ 2008 Redistributable / driver installers. Deleting them does not uninstall runtimes or drivers. Most root files and `C:\AMD` require Admin PowerShell. |
| **Windows Update & Delivery Optimization** | `C:\Windows\SoftwareDistribution\Download`, Delivery Optimization Cache (`Delete-DeliveryOptimizationCache -Force`), `C:\Windows\Temp`, `C:\$SysReset`, `C:\OneDriveTemp`, `C:\Windows.old` | Check `DoSvc` status & `Get-DeliveryOptimizationPerfSnapThisMonth`. Stop `wuauserv` before clearing `SoftwareDistribution\Download` (Admin), or clear via **Settings -> System -> Storage -> Temporary files**. |

## Tier 2: Conditional Targets (Confirm via `interactive-gate`)

- **NuGet & Local Build SDKs (`.nuget\packages`, `.gradle`, `.NET SDK`, `CodeBlocks`, `VS Build Tools`):** Safe to remove if builds run on GitHub Actions; verify `dotnet --list-runtimes` keeps `.NET Runtime` / `.NET Desktop Runtime` separate for running apps.
- **User `AppData\Local\Package Cache`:** Holds user-scope MSI/EXE setup caches (e.g., PowerToys MSI); removing it may require re-downloading the installer on repair, while `C:\ProgramData\Package Cache` remains on the Hard Blocklist.
- **WizTree MFT Whole-Drive CSV Triage:** If `WizTree64.exe` is installed (`C:\Program Files\WizTree\WizTree64.exe`), emit `& 'C:\Program Files\WizTree\WizTree64.exe' "C:\" /export="$env:TEMP\wiztree-c.csv" /admin=1 /exportfiles=0 /sortby=2` in the Admin block when deeper `ProgramData`/`Program Files`/`E:\` triage is requested, then pass `-WizTreeCsv` to `scan-storage.ps1`.
- **Suwayomi (`AppData\Local\Tachidesk`):** `Suwayomi-Server` stores live library data (`database.mv.db`, `extensions/`, `server.conf`) inside `Tachidesk\`. Only `cache\kcef` is immediately safe; `bin\kcef` (`~546 MB`) re-downloads unless `server.kcefEnabled = false` (or a replacement FlareSolverr shim is tested first).
- **`.gemini\antigravity` History:**
  - Safe orphan: `.gemini\antigravity-ide` (when `Antigravity IDE` is uninstalled) and frozen `.gemini\antigravity-backup` snapshots.
  - Safe micro-caches: `cache/`, `conversation_summaries.db.bak`, old non-doc large binaries inside `brain/` (`.xapk`, `.apk`, `.csv`).
  - Prune `brain/` and `conversations/*.db` using `annotations/*.pbtxt` (`pinned:true`) + `conversation_summaries.db` (latest `1` per `project_id`, last `N` `outside-of-project`, always keep active conversation ID).
- **Obsidian Vault & Backup Leftovers:** Remove `.freebuff` rehearsal snapshots, unused plugin caches, or stale duplicate backup folders (e.g., `Documents\Obsidian_Backups` alongside `Obsidian Backups`) only after confirming with the user; never touch vault `.md` notes or `Attachments/`.
- **App Data, Repo Bloat & Large User Items (`> 1 GB` Individual Gate):** Check `%APPDATA%\JetBrains` (if no JetBrains IDEs remain), `%APPDATA%\open-whispr\audio`, `C:\$WinREAgent` (Admin; only when `RebootPending=False`), untracked `references\oss-repos` (verify via `git ls-files`), `.mypy_cache`, and oversized `.gitnexus` indexes. Always present any item `> 1 GB` as its own selectable option via `interactive-gate`.
- **Silent Uninstaller (`/S`) Child-Process Grace Wait:** NSIS/Electron `/S` uninstallers can exit `0` while a child process finishes deleting files for 15–20s; pause/re-check `Get-Process` before sweeping leftover `data/` directories.
- **Overlapping Apps:** Check duplicate installs (e.g., per-machine vs. per-user `Obsidian`), orphan companion services (e.g., `BlueStacks Services` without BlueStacks), and functional overlaps (`PDF-XChange` vs. `PDF Annotator` vs. `Xournal++`/`PDFgear`).

## Tier 3: Excluded as Temporary Gain (Refill Immediately)

- Browser caches (`Edge`/`Brave` `Cache`, `Code Cache`, `Service Worker`, `component_crx_cache`, `D3DSCache`) and Electron app caches (`Steam\htmlcache`, `Riot Client\Cache`, `Antigravity\Code Cache`).
- Brave `Installer\chrome.7z` (re-downloaded on next Brave update).
- GPU shader caches (`AMD\DxcCache`, `NVIDIA` shader caches) and runtime temp (`node-compile-cache`, `.bun-*.dll`).

## Tier 4: Hard Blocklist & Ecosystem-Protected (Never Delete)

- **Code Inspection LSPs:** `%USERPROFILE%\.serena\language_servers\` and `.serena\memories\` (active LSP servers used for code analysis).
- **Local AI / Embedding Models:** `%USERPROFILE%\.ollama\` and `%LOCALAPPDATA%\Programs\Ollama\` (e.g., local embedding models like `embeddinggemma-2:440m` in `ecosystem-registry.json`).
- **Ecosystem CLI & Proxy Infrastructure:** `%USERPROFILE%\.cli-hub\`, `%USERPROFILE%\.cli-proxy-api\`, `%USERPROFILE%\.local\bin\`, `%USERPROFILE%\.local\share\ecosystem-registry.json`, `%LOCALAPPDATA%\SharedLibraries\`, and `Documents\Agentic Harness\RAG Manager\cache\`.
- **DeepSeek Harness (`~/.dsh`):** Holds `.credentials.yaml`, `AGENTS.md`, `model-manager`, `sessions`, `prompts-chat`, `profiles/`, and `dsh-runtimes/` — never delete.
- **Android Keystores, ADB Trust & CLI (`~/.android`):** Holds release signing keystores (`*.jks`, `*-credentials.txt`), `adbkey`/`adbkey.pub`, and `android-cli` runtime (`cli/`, `bin/`) — never delete `~/.android/` (only `~/.android\cache` is cache).
- **Live Stacher Binaries (`~/.stacher`):** Holds active `ffmpeg.exe`, `ffprobe.exe`, `yt-dlp.exe`, `deno.exe`, `storage/`, and `subscriptions/` — only delete unpacked archive leftovers (e.g., `.zip` or `ffmpeg-master-*`).
- **`Edge\User Data`:** (`Default\File System\`, `IndexedDB`, `Extensions`) — user downloads/site data must be cleared manually inside Edge settings.
- **Active IDE/Harness Runtimes:** `Antigravity`, `.gemini\config`, `.gemini\bin`, `.gemini\antigravity\skills`, `.gemini\antigravity\mcp`.
- **Protected Windows & Media Paths:** `C:\Windows\WinSxS\` manual deletion (use elevated `DISM /Online /Cleanup-Image /StartComponentCleanup` without `/ResetBase` only), `C:\Windows\Installer\`, `C:\pagefile.sys`, `C:\swapfile.sys`, `C:\ProgramData\Package Cache\`, hard-linked media libraries across drives (`E:\Courses`, `E:\Videos`), Recycle Bin, and installed games unless explicitly requested.
