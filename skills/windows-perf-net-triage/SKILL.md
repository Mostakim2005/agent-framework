---
name: windows-perf-net-triage
description: >-
  Use when diagnosing sudden Windows internet speed caps (e.g. 10 Mbps / ~1.2 MB/s link fallback),
  sluggishness or stuttering at low CPU usage (10-20%), disk queue saturation, Windows Update/CBS
  repair thrashing, or ephemeral TCP/UDP port exhaustion stalling loopback IPC. Do NOT use for
  code security audits (use code-audit) or Linux/macOS hosts.
---

# Windows Performance & Network Triage (`windows-perf-net-triage`)

Read-only triage playbook for separating physical link fallbacks, disk/servicing contention, and ephemeral port exhaustion from CPU throttling on Windows.

## 1. Real Python Resolution (Avoid Windows Store Stub)
Bare `python` on Windows can hit `%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe` and fail silently. When running Python helpers (such as `power_profiles.py`), prefer `%LOCALAPPDATA%\Python\pythoncore-*\python.exe` or `uv run --no-project python`.

## 2. Sudden Network Speed Cap (e.g., ~1.2 MB/s)
A hard ceiling near `1.1–1.25 MB/s` usually means `10 Mbps` physical Ethernet negotiation (`10BASE-T`), not ISP throttling:
1. Check `Get-NetAdapter | Select-Object Name, Status, LinkSpeed, FullDuplex, MediaConnectionState` and `netsh wlan show interfaces`.
2. Check `Get-NetAdapterAdvancedProperty` for `Speed & Duplex`, `Energy-Efficient Ethernet`, `Green Ethernet`, `Power Saving Mode`, and `Gigabit Lite`.
3. Inspect `Microsoft-Windows-NetworkProfile/Operational` (`Event IDs 4001/4002/4004`) for recent link flaps (often caused by a nudged/dusty RJ45 plug or power-saving latch).
4. Rule out proxy/VPN (`netsh winhttp show proxy`, disconnected VPN adapters), packet loss (ping gateway + `1.1.1.1`), and `DoSvc` / live `Bytes Total/sec` before changing adapter properties.
5. Fix path: firmly reseat/swap the Ethernet cable; if still stuck at `10 Mbps`, provide an Admin PowerShell snippet disabling `Energy-Efficient Ethernet`, `Green Ethernet`, and `Power Saving Mode`.

## 3. Sluggishness / Stuttering at Low CPU (10–20%)
1. **Rule out CPU/thermal throttling first:** Run `power_profiles.py status --json` (using real Python), `Get-CimInstance Win32_Processor`, and `\Processor Information(_Total)\% Processor Performance` / `% DPC Time` / `% Interrupt Time`.
2. **Check per-disk saturation & page-read bursts:** Sample `\PhysicalDisk(*)\% Disk Time`, `\PhysicalDisk(*)\Avg. Disk Queue Length`, `\PhysicalDisk(*)\Avg. Disk sec/Read`, and `\Memory\Page Reads/sec`. Separate NVMe `C:` vs. secondary SATA HDD `E:` spikes (`SearchIndexer`, `IDMan`, `Everything`, `MsMpEng`).
3. **Check Windows Update / CBS repair thrashing & power cuts:**
   - Check `RebootRequired` / `RebootPending` registry keys, `Get-HotFix` / Windows Update COM history, and `C:\Windows\Logs\CBS\CBS.log`.
   - Look for `0x80070306` / `0x800f0915 (CBS_E_REPAIR_CONTENT_MISSING)` (common on stripped/custom Windows builds like AtlasOS) and recent `Kernel-Power 41` / `EventLog 6008` hard power losses mid-update.
4. **Check Ephemeral TCP/UDP Port Exhaustion (Loopback IPC Stalls):**
   - Check `System` Event Log for `Tcpip 4231` (TCP ports exhausted), `Tcpip 4266` (UDP ports exhausted), `DNS-Client 1014`, and live `Get-NetTCPConnection` `TimeWait` socket counts.
   - High-connection P2P clients (e.g., `qBittorrent` `MaxConnections=200`, `MaxHalfOpenConnections=20`) can saturate ephemeral ports and stall `127.0.0.1` loopback IPC across Antigravity/local MCP tools. Note: editing `%APPDATA%\qBittorrent\qBittorrent.ini` requires `qBittorrent` to be closed first (remember `MinimizeToTray`/`CloseToTray`).
