#!/usr/bin/env python3
"""Wireless ADB helper for pairing, reconnecting, port-reversing, and screenshots."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

STATE_PATH = Path.home() / ".android" / "wireless_devices.json"


def find_adb() -> str:
    """Locate adb.exe on PATH or in standard Android SDK location."""
    hit = shutil.which("adb")
    if hit:
        return hit
    sdk_adb = Path.home() / "AppData" / "Local" / "Android" / "Sdk" / "platform-tools" / "adb.exe"
    if sdk_adb.is_file():
        return str(sdk_adb)
    raise FileNotFoundError("adb executable not found on PATH or %LOCALAPPDATA%\\Android\\Sdk\\platform-tools")


def find_android_cli() -> str | None:
    """Locate Google Android CLI (`android.exe`) if installed."""
    hit = shutil.which("android")
    if hit:
        return hit
    win_cli = Path.home() / "AppData" / "AndroidCLI" / "android.exe"
    if win_cli.is_file():
        return str(win_cli)
    nix_cli = Path.home() / ".local" / "bin" / "android"
    if nix_cli.is_file():
        return str(nix_cli)
    return None


def _run(cmd: list[str], timeout: int = 20) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def load_state() -> dict[str, Any]:
    if STATE_PATH.is_file():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"last_ip": None, "last_port": None, "last_serial": None, "reverse_ports": [8770]}


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8", newline="\n")


def list_devices(adb: str) -> list[dict[str, str]]:
    res = _run([adb, "devices", "-l"])
    devices: list[dict[str, str]] = []
    for line in res.stdout.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) < 2:
            continue
        serial, status = parts[0], parts[1]
        meta = {"serial": serial, "status": status}
        for tok in parts[2:]:
            if ":" in tok:
                k, v = tok.split(":", 1)
                meta[k] = v
        devices.append(meta)
    return devices


def discover_mdns(adb: str) -> list[dict[str, str]]:
    res = _run([adb, "mdns", "services"])
    if not res.stdout.strip() or "daemon started" in res.stderr:
        time.sleep(0.8)
        res = _run([adb, "mdns", "services"])
    found: list[dict[str, str]] = []
    for line in res.stdout.splitlines():
        m = re.search(r"(\S+)\s+(_adb[^\s]+)\s+([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+):([0-9]+)", line)
        if m:
            found.append({"name": m.group(1), "service": m.group(2), "ip": m.group(3), "port": m.group(4)})
    return found


def apply_reverse_ports(adb: str, serial: str, ports: list[int]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for p in ports:
        r = _run([adb, "-s", serial, "reverse", f"tcp:{p}", f"tcp:{p}"])
        results.append({"port": p, "ok": r.returncode == 0, "output": (r.stdout or r.stderr).strip()})
    return results


def open_url(adb: str, serial: str, url: str) -> dict[str, Any]:
    r = _run([adb, "-s", serial, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url])
    return {"url": url, "ok": r.returncode == 0, "output": (r.stdout or r.stderr).strip()}


def pick_serial(adb: str, preferred: str | None = None) -> str:
    devs = [d for d in list_devices(adb) if d["status"] == "device"]
    if not devs:
        raise RuntimeError("No online ADB device found. Run `connect` first.")
    if preferred:
        for d in devs:
            if d["serial"] == preferred:
                return preferred
    for d in devs:
        if ":" in d["serial"]:
            return d["serial"]
    return devs[0]["serial"]


def _parse_ports(raw: str | None, default_ports: list[int]) -> list[int]:
    if not raw:
        return default_ports
    return [int(x.strip()) for x in raw.split(",") if x.strip()]


def cmd_doctor(adb: str, as_json: bool) -> int:
    state = load_state()
    devs = list_devices(adb)
    mdns = discover_mdns(adb)
    revs: dict[str, list[str]] = {}
    for d in devs:
        if d["status"] == "device":
            r = _run([adb, "-s", d["serial"], "reverse", "--list"])
            revs[d["serial"]] = [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    pub_key = Path.home() / ".android" / "adbkey.pub"
    identity = pub_key.read_text(encoding="utf-8").strip().split()[-1] if pub_key.is_file() else None
    payload = {
        "adb": adb,
        "android_cli": find_android_cli(),
        "paired_identity": identity,
        "devices": devs,
        "mdns_services": mdns,
        "reverse_forwards": revs,
        "saved_state": state,
    }
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"adb: {adb} | android_cli: {payload['android_cli'] or 'not installed'} | identity: {identity}")
        print(f"devices ({len(devs)}):", devs)
        print(f"reverse:", revs)
    return 0


def cmd_connect(adb: str, args: argparse.Namespace) -> int:
    state = load_state()
    ports = _parse_ports(args.reverse, state.get("reverse_ports") or [8770])
    devs = [d for d in list_devices(adb) if d["status"] == "device"]
    target_serial: str | None = None
    msg = ""

    if args.ip and args.port:
        candidate = f"{args.ip}:{args.port}"
        r = _run([adb, "connect", candidate])
        msg = (r.stdout or r.stderr).strip()
        if "connected" in msg.lower():
            target_serial = candidate
    else:
        # Check already online wireless device first
        for d in devs:
            if ":" in d["serial"] and (not args.ip or d["serial"].startswith(f"{args.ip}:")):
                target_serial = d["serial"]
                msg = f"already connected: {target_serial}"
                break

        if not target_serial:
            # Try mDNS wireless discovery
            for svc in discover_mdns(adb):
                if "_adb-tls-connect" in svc["service"]:
                    candidate = f"{svc['ip']}:{svc['port']}"
                    r = _run([adb, "connect", candidate])
                    msg = (r.stdout or r.stderr).strip()
                    if "connected" in msg.lower():
                        target_serial = candidate
                        break

        if not target_serial:
            ip = args.ip or state.get("last_ip")
            port = args.port or state.get("last_port")
            if not ip or not port:
                raise RuntimeError("No active mDNS/device found; pass --ip and --port from Wireless debugging screen.")
            candidate = f"{ip}:{port}"
            r = _run([adb, "connect", candidate])
            msg = (r.stdout or r.stderr).strip()
            if "connected" in msg.lower():
                target_serial = candidate

    if not target_serial:
        raise RuntimeError(f"Failed to connect: {msg}")

    ip_part, port_part = target_serial.rsplit(":", 1) if ":" in target_serial else (state.get("last_ip"), state.get("last_port"))
    state.update({"last_ip": ip_part, "last_port": int(port_part) if str(port_part).isdigit() else port_part, "last_serial": target_serial, "reverse_ports": ports})
    save_state(state)

    rev_res = apply_reverse_ports(adb, target_serial, ports)
    open_res = open_url(adb, target_serial, args.open_url) if args.open_url else None
    out = {"serial": target_serial, "connect_message": msg, "reverse": rev_res, "opened": open_res}
    print(json.dumps(out, indent=2) if args.json else f"Connected {target_serial}; reversed {ports}")
    return 0


def cmd_pair(adb: str, args: argparse.Namespace) -> int:
    r = _run([adb, "pair", f"{args.ip}:{args.port}", str(args.code)], timeout=30)
    out_txt = (r.stdout or r.stderr).strip()
    if r.returncode != 0:
        raise RuntimeError(f"adb pair failed: {out_txt}")
    state = load_state()
    state["last_ip"] = args.ip
    if args.connect_port:
        state["last_port"] = int(args.connect_port)
    save_state(state)
    if args.connect_port:
        ns = argparse.Namespace(ip=args.ip, port=args.connect_port, reverse=args.reverse, open_url=args.open_url, json=args.json)
        return cmd_connect(adb, ns)
    print(json.dumps({"paired": f"{args.ip}:{args.port}", "output": out_txt}, indent=2) if args.json else out_txt)
    return 0


def cmd_usb_to_wifi(adb: str, args: argparse.Namespace) -> int:
    devs = [d for d in list_devices(adb) if d["status"] == "device" and ":" not in d["serial"]]
    if not devs:
        raise RuntimeError("No USB-connected online device found.")
    usb_serial = devs[0]["serial"]
    ip_res = _run([adb, "-s", usb_serial, "shell", "ip", "-f", "inet", "addr", "show", "wlan0"])
    m = re.search(r"inet\s+([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)/", ip_res.stdout)
    if not m:
        raise RuntimeError(f"Could not determine wlan0 IP on {usb_serial}: {ip_res.stdout}")
    phone_ip = m.group(1)
    tp = _run([adb, "-s", usb_serial, "tcpip", str(args.port)])
    if tp.returncode != 0:
        raise RuntimeError(f"adb tcpip failed: {(tp.stdout or tp.stderr).strip()}")
    ns = argparse.Namespace(ip=phone_ip, port=args.port, reverse=args.reverse, open_url=args.open_url, json=args.json)
    return cmd_connect(adb, ns)


def cmd_capture(adb: str, args: argparse.Namespace) -> int:
    serial = pick_serial(adb, args.device)
    out_path = Path(args.out) if args.out else (Path.home() / "Downloads" / "phone-screen.png")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    android_cli = find_android_cli()
    if args.annotate and android_cli:
        r = _run([android_cli, "screen", "capture", "--device", serial, "--annotate", "--output", str(out_path)], timeout=30)
        if r.returncode != 0:
            raise RuntimeError(f"android screen capture failed: {(r.stdout or r.stderr).strip()}")
    else:
        raw = subprocess.check_output([adb, "-s", serial, "exec-out", "screencap", "-p"], timeout=25)
        out_path.write_bytes(raw)
    payload = {"serial": serial, "path": str(out_path), "bytes": out_path.stat().st_size, "annotated": bool(args.annotate and android_cli)}
    print(json.dumps(payload, indent=2) if args.json else f"Saved screenshot -> {out_path} ({payload['bytes']} bytes)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Wireless ADB & Real-Device Testing Helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("doctor", help="Check adb, android CLI, devices, mDNS, and reverse tunnels")
    d.add_argument("--json", action="store_true")

    c = sub.add_parser("connect", help="Connect wirelessly and set up reverse port forwards")
    c.add_argument("--ip", help="Phone LAN IP (defaults to mDNS or last saved IP)")
    c.add_argument("--port", type=int, help="Wireless debugging port")
    c.add_argument("--reverse", help="Comma-separated localhost ports to reverse-forward (default: 8770)")
    c.add_argument("--open-url", help="Optional URL to launch in phone browser after connecting")
    c.add_argument("--json", action="store_true")

    p = sub.add_parser("pair", help="One-time Android 11+ wireless ADB pairing")
    p.add_argument("--ip", required=True)
    p.add_argument("--port", type=int, required=True, help="Pairing popup port")
    p.add_argument("--code", required=True, help="6-digit pairing code")
    p.add_argument("--connect-port", type=int, help="Main Wireless debugging port to connect right after pairing")
    p.add_argument("--reverse", help="Comma-separated ports to reverse-forward")
    p.add_argument("--open-url", help="Optional URL to open after connecting")
    p.add_argument("--json", action="store_true")

    u = sub.add_parser("usb-to-wifi", help="Switch a USB-attached device to fixed-port Wi-Fi ADB")
    u.add_argument("--port", type=int, default=5555)
    u.add_argument("--reverse")
    u.add_argument("--open-url")
    u.add_argument("--json", action="store_true")

    s = sub.add_parser("capture", help="Save a phone PNG screenshot cleanly")
    s.add_argument("--device", help="Target ADB serial")
    s.add_argument("--out", help="Output PNG path")
    s.add_argument("--annotate", action="store_true", help="Use `android screen capture --annotate` if android CLI is installed")
    s.add_argument("--json", action="store_true")

    args = parser.parse_args()
    adb = find_adb()
    if args.cmd == "doctor":
        return cmd_doctor(adb, args.json)
    if args.cmd == "connect":
        return cmd_connect(adb, args)
    if args.cmd == "pair":
        return cmd_pair(adb, args)
    if args.cmd == "usb-to-wifi":
        return cmd_usb_to_wifi(adb, args)
    if args.cmd == "capture":
        return cmd_capture(adb, args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
