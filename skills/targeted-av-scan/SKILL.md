---
name: targeted-av-scan
description: >-
  Run fast, targeted Windows Defender security scans focused on executable/script files and
  persistence hotspots (Scheduled Tasks, Startup, Run keys, Defender exclusions) without scanning
  gigabytes of inert game assets, videos, or books. Use when auditing cracked/downloaded folders,
  verifying cleanup after malware removal, or checking Windows persistence anomalies. Do NOT use for static code security audits (use code-audit) or full-drive media scans.
---

# Targeted Security Scan (`targeted-av-scan`)

Fast, deterministic Windows Defender scanner + persistence auditor (Python 3 stdlib only). Scans only executable/script extensions in target folders instead of wasting time on large `.pak`/`.bin`/video/book files, and audits Windows Scheduled Tasks, Run keys, and Defender exclusions.

## 1. Standard Commands (Use `--json` When Parsing Output)

Run via the global shim `av-scan` (or directly via Python):

```powershell
# 1. Audit persistence hotspots (hidden/script scheduled tasks, Startup/Run anomalies, exclusions)
av-scan audit --json

# 2. Preview what will be scanned (counts & GB) without invoking MpCmdRun.exe
av-scan scan --dry-run --json

# 3. Scan default hotspots (Downloads, Temp, Public, plus any local paths.avScanExtraRoots / TARGETED_AV_EXTRA_ROOTS) for executables & scripts
av-scan scan

# 4. Full recommended security sweep (run in Administrator PowerShell for QuickScan + exclusions)
av-scan scan --quick-scan --include-archives --json

# 5. Scan custom folder(s)
av-scan scan --paths "D:\Downloads\Apps" "C:\ProgramData" --include-archives
```

*(Direct Python path: `python "%USERPROFILE%\.agent-framework\skills\targeted-av-scan\scripts\targeted_av_scan.py" ...`)*

See [references/runbook.md](references/runbook.md) for the full operations runbook, Defender event-log diagnostics, remediation checklist, and weak-model sweep playbook.

## 2. Exit Codes & Edge Cases Handled
- **Exit `0`:** Clean (`threats` is empty; check `errors` for any locked files that could not be opened).
- **Exit `2`:** Threat detected by `MpCmdRun.exe` (never confused with file-lock/access errors).
- **Exit `1`:** Fatal configuration or missing `MpCmdRun.exe` error.
- **No false positives on `C:\` / inert media:** Only scans risky extensions (`.exe`, `.dll`, `.msi`, `.msix`, `.bat`, `.cmd`, `.ps1`, `.vbs`, `.vbe`, `.js`, `.jse`, `.wsf`, `.scr`, `.com`, `.hta`, `.lnk`; plus `.zip`, `.rar`, `.7z`, `.iso` when `--include-archives` is passed).
- **Deduplicated roots & size guard:** Normalizes overlapping paths (e.g., `%TEMP%` vs `%LOCALAPPDATA%\Temp`) and skips oversized single binaries above `--max-file-mb` (default `500` MB) unless `--include-large` is set, listing skipped files in output.
- **Admin vs. non-admin:** Runs cleanly as a standard user for file scans and user-level tasks; notes `"requires_admin"` for Defender exclusions and `QuickScan` if elevation is absent.
