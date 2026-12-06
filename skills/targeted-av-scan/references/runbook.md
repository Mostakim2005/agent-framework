# Targeted AV Scan Operations Runbook (`RUNBOOK.md`)
Operations and incident-response guide so humans and low-quota / weaker models can run targeted Windows Defender scans, audit persistence hotspots, and triage findings deterministically without scanning multi-gigabyte media/game assets.

## 1. Quickstart Commands
* **Persistence & Exclusion Audit (Read-Only):** `av-scan audit --json`
* **Dry-Run Target Preview (Count + MB):** `av-scan scan --dry-run --json`
* **Standard Targeted Scan (No Admin Needed):** `av-scan scan`
* **Full Recommended Sweep (Run in Admin PowerShell):** `av-scan scan --quick-scan --include-archives --json`
* **Offline Boot Scan (If Active Loader Persists):** `Start-MpWDOScan` *(Admin PowerShell; reboots PC)*

## 2. CLI Navigation Guide

| Command | Purpose | Key Flags | Example |
| :--- | :--- | :--- | :--- |
| `av-scan audit` | Audit hidden/script Scheduled Tasks, `Run`/`RunOnce` keys, and Defender exclusions | `--json` | `av-scan audit --json` |
| `av-scan scan` | Scan executable/script files via `MpCmdRun.exe -ScanType 3` | `--paths`, `--include-archives`, `--include-programdata`, `--include-large`, `--max-file-mb`, `--quick-scan`, `--dry-run`, `--json` | `av-scan scan --paths "D:\Downloads\Apps" "Downloads" --include-archives` |

**Default scan roots (deduplicated automatically):** `%USERPROFILE%\Downloads`, `%TEMP%`, `%LOCALAPPDATA%\Temp`, `C:\Users\Public`, plus any local extra roots configured in `%USERPROFILE%\.local\share\ecosystem-registry.json` (`paths.avScanExtraRoots`) or the `TARGETED_AV_EXTRA_ROOTS` environment variable.
**Default scanned extensions:** `.exe`, `.dll`, `.msi`, `.msix`, `.bat`, `.cmd`, `.ps1`, `.psm1`, `.vbs`, `.vbe`, `.js`, `.jse`, `.wsf`, `.wsh`, `.scr`, `.com`, `.hta`, `.lnk` (add `.zip`, `.rar`, `.7z`, `.iso` with `--include-archives`).

## 3. Targeted Test & Smoke Matrix

| Feature / Area | Targeted Unit Test | 1-Line Smoke Check |
| :--- | :--- | :--- |
| File filtering, dedupe, classification, audit | `python "%USERPROFILE%\.agent-framework\tests\test_targeted_av_scan.py" -v` | `av-scan scan --dry-run --json` |
| Live Windows task & Run-key audit | `python "%USERPROFILE%\.agent-framework\tests\test_targeted_av_scan.py" -v` | `av-scan audit --json` |

## 4. Diagnostics, Logs & Persistence Hotspots
* **Defender Detection Log (Event Viewer / PowerShell):**
  ```powershell
  Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Windows Defender/Operational'; Id=1116,1117} -MaxEvents 15 | Format-List TimeCreated, Id, Message
  ```
* **Defender Exclusions Check (Admin PowerShell):**
  ```powershell
  Get-MpPreference | Select-Object ExclusionPath, ExclusionProcess, ExclusionExtension
  ```
* **Common Persistence Hotspots Checked:**
  * Root & hidden Scheduled Tasks (`\` and `Get-ScheduledTask | Where-Object { $_.Settings.Hidden }`)
  * `HKCU:\Software\Microsoft\Windows\CurrentVersion\Run` / `RunOnce` and `HKLM:\...\Run` / `RunOnce`
  * `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`
  * Hidden cache drop folders: `%LOCALAPPDATA%\Microsoft\Windows\WebCache\`, `%LOCALAPPDATA%\Microsoft\Windows\INetCache\`
* **CLI Wrapper & Script Locations:**
  * Global shim: `%USERPROFILE%\.local\bin\av-scan.cmd`
  * Script: `%USERPROFILE%\.agent-framework\skills\targeted-av-scan\scripts\targeted_av_scan.py`

## 5. Common Failures, Exit Codes & Exact Fixes

| Symptom / Exit Code | Likely Cause | Exact Fix |
| :--- | :--- | :--- |
| Exit code `0` | Scan clean (no threats) | Check `errors` array for any locked files that could not be read |
| Exit code `2` | `MpCmdRun.exe` detected a threat (`threats` non-empty) | Inspect `threats[].path` and `output`; quarantine/delete file and re-run `av-scan audit --json` |
| `exclusions: "requires_admin"` | Standard (non-elevated) terminal | Re-run `av-scan audit --json` in **Administrator PowerShell** |
| Files listed in `errors` (`rc=-2` / non-zero) | File locked by running app or timed out | Close the locking app or raise `--file-timeout 180` and re-scan that specific path |
| Installers listed in `skipped_large` | Binary exceeds `--max-file-mb` (`500` MB default) | Re-run targeting just that file/folder with `--include-large` |
| `MpCmdRun.exe not found` | Defender disabled or non-standard path | Verify `Test-Path "$env:ProgramFiles\Windows Defender\MpCmdRun.exe"` |
| Hidden Scheduled Task won't delete in standard shell | Task registered with elevated rights (`Access is denied`) | Run `Unregister-ScheduledTask -TaskPath '<path>' -TaskName '<name>' -Confirm:$false` in **Administrator PowerShell** |

## 6. Repeatable Weak-Model Security Sweep Playbook

```text
=== CHANGE ONLY THIS BLOCK ===
EXTRA_PATHS = ""              # e.g. "C:\ProgramData" or "D:\Downloads"
INCLUDE_ARCHIVES = true
QUICK_SCAN = true             # requires Administrator PowerShell
DRY_RUN = false
=== END EDIT BLOCK ===

1. Audit persistence first (non-destructive):
   av-scan audit --json
   - Inspect flagged_tasks and flagged_runs; ignore verified vendor updaters if path is trusted.
   - If running as Admin, verify exclusions has no broad paths (C:\, AppData, Temp, MSBuild.exe).
2. Preview target count before scanning:
   av-scan scan --dry-run --json
3. Run targeted scan (omit --quick-scan if not elevated):
   av-scan scan --quick-scan --include-archives --json
4. If exit code is 2 (threat found) or flagged_tasks reveals an untrusted WebCache/INetCache/Temp task:
   - Stop and report exact threat/task paths to the user before deleting anything unless explicitly authorized.
5. Verify clean state after remediation:
   av-scan audit --json
   av-scan scan --dry-run --json
```
