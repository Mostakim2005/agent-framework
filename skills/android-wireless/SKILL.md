---
name: android-wireless
description: Runbook and helper script (`adb_wireless.py`) for connecting physical Android phones over Wireless ADB, auto-forwarding localhost dev servers via `adb reverse`, capturing screenshots/UI dumps, and opening URLs in Android Chrome for real-device UI inspection. Do NOT use for Android emulator/AVD management (use android-device-hub) or iOS devices.
---

# Wireless ADB & Real-Device Testing (`android-wireless`)

Use this skill when connecting a physical Android phone over Wi-Fi, forwarding local PC ports (`127.0.0.1:<PORT>`) to the phone's browser (`adb reverse`), opening test URLs on the phone, or capturing live device screenshots/layouts. Pairs with `android-cli` / `android-device-hub` (without modifying third-party plugin files).

## 1. Quick Commands (`scripts/adb_wireless.py`)

Run `scripts/adb_wireless.py` (resolved relative to this `SKILL.md`):

```powershell
# Check adb, android CLI, attached devices, mDNS, and saved reverse ports
python scripts/adb_wireless.py doctor --json

# Reconnect (tries already-connected -> mDNS -> saved/given IP:port), forward port 8770, and open URL on phone
python scripts/adb_wireless.py connect --port 39409 --reverse 8770 --open-url "http://127.0.0.1:8770"

# One-time wireless pairing (Android 11+ "Pair device with pairing code")
python scripts/adb_wireless.py pair --ip 192.168.0.101 --port 37123 --code 123456 --connect-port 39409 --reverse 8770

# USB-once -> fixed port 5555 Wi-Fi ADB (survives until phone reboot)
python scripts/adb_wireless.py usb-to-wifi --reverse 8770

# Capture PNG screenshot cleanly (never use PowerShell '>' redirection on binary stdout)
python scripts/adb_wireless.py capture --out "$env:USERPROFILE\Downloads\phone-screen.png" --json
```

## 2. How Reconnecting Works (What Is Automatic vs. Manual)

1. **Pairing (`adb pair`) is one-time:** Stored in `~/.android/adbkey.pub` (`user@hostname`) and on the phone under **Developer options → Wireless debugging → Paired devices**.
2. **Android 11+ randomizes the Wireless Debugging port** whenever **Wireless debugging** is toggled off/on or the phone reboots.
   * Run `python scripts/adb_wireless.py connect --reverse 8770` first — if `adb mdns services` discovers the phone or the previous port is still open, it reconnects with zero input.
   * Otherwise check the new `IP:PORT` on the phone's **Wireless debugging** screen and pass `--port <NEW_PORT>`.
   * For a predictable fixed port `5555` until reboot, plug USB once and run `python scripts/adb_wireless.py usb-to-wifi --reverse 8770`.
3. **Important Windows Daemon Note:** Subprocesses inside sandboxed agent shells stop their `adb.exe` server on exit. If `adb reverse` says `device not found` in your own PowerShell window, run `adb_wireless.py connect` once from your own PowerShell so the background `adb.exe` daemon stays alive.

## 3. Accessing Localhost Web GUIs on the Phone

Loopback-bound servers (like Database Manager on `127.0.0.1:8770`) reject LAN IPs by design. `adb reverse tcp:<PORT> tcp:<PORT>` forwards `http://127.0.0.1:<PORT>` in Android Chrome straight to your PC's `127.0.0.1:<PORT>` over ADB.

* Forward multiple ports at once: `--reverse 8770,3000,5173`
* Inspect phone Chrome DOM/console from PC desktop Chrome: open `chrome://inspect/#devices`

## 4. Visual Inspection Rules

* If `android.exe` (`~/AppData/AndroidCLI/android.exe`) is installed, **Android Device Hub** mirrors the connected wireless device live in its pane, and `android layout --device <serial> --pretty` / `android screen capture --device <serial> --annotate -o <path>` work natively.
* For WebViews and mobile Chrome pages where `android layout` omits DOM elements, use `capture` (PNG) and inspect the image directly.
