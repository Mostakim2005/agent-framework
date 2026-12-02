#!/usr/bin/env python3
"""Query and safely update the local ecosystem registry, SharedLibraries manifest, and .local/bin tools.

Zero third-party dependencies (Python 3 standard library only).
"""

import argparse
import datetime
import json
import os
import pathlib
import re
import sys


def default_registry_path() -> pathlib.Path:
    return pathlib.Path.home() / ".local" / "share" / "ecosystem-registry.json"


def default_libraries_path() -> pathlib.Path:
    local_app = os.environ.get("LOCALAPPDATA")
    base = pathlib.Path(local_app) if local_app else (pathlib.Path.home() / "AppData" / "Local")
    return base / "SharedLibraries" / "libraries.json"


def default_bin_dir() -> pathlib.Path:
    return pathlib.Path.home() / ".local" / "bin"


def read_json(path: pathlib.Path) -> dict:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def atomic_write_json(path: pathlib.Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    tmp.write_bytes(text.encode("utf-8"))
    tmp.replace(path)


def extract_ports(registry: dict) -> list[dict]:
    found = []
    for section in ("apps", "services"):
        group = registry.get(section) or {}
        if not isinstance(group, dict):
            continue
        for name, entry in group.items():
            if not isinstance(entry, dict):
                continue
            for key, val in entry.items():
                if isinstance(val, int) and ("port" in key.lower()) and 1 <= val <= 65535:
                    found.append({"port": val, "source": f"{section}.{name}.{key}"})
                elif isinstance(val, str):
                    for m in re.finditer(r"127\.0\.0\.1:(\d{2,5})", val):
                        found.append({"port": int(m.group(1)), "source": f"{section}.{name}.{key}", "url": val})
    # Deduplicate by (port, source)
    seen = set()
    unique = []
    for item in sorted(found, key=lambda x: (x["port"], x["source"])):
        sig = (item["port"], item["source"])
        if sig not in seen:
            seen.add(sig)
            unique.append(item)
    return unique


def search_ecosystem(query: str, reg_path: pathlib.Path, lib_path: pathlib.Path, bin_dir: pathlib.Path) -> dict:
    q = query.strip().lower()
    terms = [t for t in re.split(r"\s+", q) if t]

    def matches(blob: str) -> bool:
        if not terms:
            return True
        low = blob.lower()
        return all(t in low for t in terms)

    registry = read_json(reg_path)
    libraries = read_json(lib_path)

    reg_hits = {}
    for section in ("apps", "services", "toolchains", "pythonPackages", "paths"):
        group = registry.get(section)
        if not isinstance(group, dict):
            continue
        matched = {}
        for k, v in group.items():
            blob = f"{section} {k} {json.dumps(v, ensure_ascii=False)}"
            if matches(blob):
                matched[k] = v
        if matched:
            reg_hits[section] = matched

    lib_hits = []
    for lib in libraries.get("libraries") or []:
        if not isinstance(lib, dict):
            continue
        blob = json.dumps(lib, ensure_ascii=False)
        if matches(blob):
            lib_hits.append({
                "id": lib.get("id"),
                "name": lib.get("name"),
                "category": lib.get("category"),
                "sharedPath": lib.get("sharedPath"),
                "status": lib.get("status"),
            })

    bin_hits = []
    if bin_dir.is_dir():
        for p in sorted(bin_dir.iterdir()):
            if p.is_file() and ".old-" not in p.name and matches(p.name):
                bin_hits.append(str(p))

    return {
        "query": query,
        "registry_path": str(reg_path),
        "libraries_path": str(lib_path),
        "bin_dir": str(bin_dir),
        "contract": registry.get("contract"),
        "registry_matches": reg_hits,
        "library_matches": lib_hits,
        "bin_matches": bin_hits,
    }


def parse_field_value(raw: str):
    low = raw.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    if (raw.startswith("{") and raw.endswith("}")) or (raw.startswith("[") and raw.endswith("]")):
        return json.loads(raw)
    return raw


def register_library_entry(args) -> dict:
    lib_path = pathlib.Path(args.libraries)
    manifest = read_json(lib_path)
    if not manifest:
        manifest = {
            "manifestVersion": "1.1.0",
            "rootPath": str(lib_path.parent),
            "updatedAt": "",
            "description": "Central shared offline runtime libraries repository",
            "libraries": [],
        }

    libs = manifest.setdefault("libraries", [])
    if not isinstance(libs, list):
        raise ValueError(f"'libraries' in {lib_path} is not a JSON array.")

    idx = next((i for i, item in enumerate(libs) if isinstance(item, dict) and item.get("id") == args.key), None)
    if args.value_json:
        entry = json.loads(args.value_json)
        if not isinstance(entry, dict):
            raise ValueError("--value-json for --target libraries must be a JSON object.")
    elif args.field:
        entry = dict(libs[idx]) if idx is not None else {"id": args.key, "bundledInApp": False, "bundledPath": "", "status": "ready"}
        for item in args.field:
            if "=" not in item:
                raise ValueError(f"Invalid --field '{item}' (expected key=value).")
            fk, fv = item.split("=", 1)
            entry[fk.strip()] = parse_field_value(fv.strip())
    else:
        raise ValueError("Provide --field key=value or --value-json <json> for --target libraries.")

    entry["id"] = args.key
    if idx is not None:
        libs[idx] = entry
    else:
        libs.append(entry)

    manifest["updatedAt"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    atomic_write_json(lib_path, manifest)
    return {"updated": f"libraries.{args.key}", "libraries_path": str(lib_path), "value": entry}


def register_entry(args) -> dict:
    if args.target == "libraries":
        return register_library_entry(args)

    if not args.section:
        raise ValueError("--section is required when --target is 'registry'.")

    reg_path = pathlib.Path(args.registry)
    registry = read_json(reg_path)
    if not registry:
        registry = {"schemaVersion": 2, "apps": {}, "services": {}, "toolchains": {}, "paths": {}}

    section = args.section
    bucket = registry.setdefault(section, {})
    if not isinstance(bucket, dict):
        raise ValueError(f"Section '{section}' in {reg_path} is not a JSON object.")

    if args.value_json:
        value = json.loads(args.value_json)
    elif args.field:
        existing = bucket.get(args.key)
        value = dict(existing) if isinstance(existing, dict) else {}
        for item in args.field:
            if "=" not in item:
                raise ValueError(f"Invalid --field '{item}' (expected key=value).")
            fk, fv = item.split("=", 1)
            value[fk.strip()] = parse_field_value(fv.strip())
    elif args.value is not None:
        value = args.value
    else:
        raise ValueError("Provide --field key=value, --value <string>, or --value-json <json>.")

    # Check port collisions when adding/updating an app or service
    if section in ("apps", "services") and isinstance(value, dict):
        existing_ports = extract_ports(registry)
        new_ports = set()
        for k, v in value.items():
            if isinstance(v, int) and "port" in k.lower():
                new_ports.add(v)
            elif isinstance(v, str):
                for m in re.finditer(r"127\.0\.0\.1:(\d{2,5})", v):
                    new_ports.add(int(m.group(1)))
        prefix = f"{section}.{args.key}."
        conflicts = [p for p in existing_ports if p["port"] in new_ports and not p["source"].startswith(prefix)]
        if conflicts and not args.allow_port_conflict:
            raise ValueError(f"Port conflict detected: {conflicts}")

    bucket[args.key] = value
    registry["updatedAt"] = datetime.date.today().isoformat()
    atomic_write_json(reg_path, registry)
    return {"updated": f"{section}.{args.key}", "registry_path": str(reg_path), "value": value}


def render_search_text(res: dict) -> str:
    lines = [f"# Ecosystem Lookup (`{res['query'] or '*'}`)"]
    if res.get("contract"):
        lines.append(f"- **Contract:** `{res['contract']}`")

    reg = res["registry_matches"]
    if reg:
        for section, items in reg.items():
            lines.append(f"\n## registry.{section} ({len(items)})")
            for k, v in items.items():
                summary = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                lines.append(f"- **`{k}`:** `{summary}`")

    libs = res["library_matches"]
    if libs:
        lines.append(f"\n## SharedLibraries ({len(libs)})")
        for lib in libs:
            lines.append(f"- **`{lib['id']}`** ({lib.get('category', '')}) -> `{lib.get('sharedPath', '')}`")

    bins = res["bin_matches"]
    if bins:
        lines.append(f"\n## .local\\bin ({len(bins)})")
        for b in bins:
            lines.append(f"- `{b}`")

    if not reg and not libs and not bins:
        lines.append("\nNo matches found in ecosystem-registry.json, SharedLibraries, or .local\\bin.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Search or update local ecosystem registry, SharedLibraries, and .local\\bin.")
    parser.add_argument("--registry", default=str(default_registry_path()), help="Path to ecosystem-registry.json")
    parser.add_argument("--libraries", default=str(default_libraries_path()), help="Path to SharedLibraries libraries.json")
    parser.add_argument("--bin-dir", default=str(default_bin_dir()), help="Path to user .local\\bin")

    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Search apps, services, toolchains, pythonPackages, SharedLibraries, and .local\\bin")
    p_search.add_argument("query", nargs="*", help="Keyword(s) to match (omit to list all)")
    p_search.add_argument("--json", action="store_true", help="Emit JSON output")

    p_ports = sub.add_parser("ports", help="List all registered localhost ports to avoid collisions")
    p_ports.add_argument("--json", action="store_true", help="Emit JSON output")

    p_reg = sub.add_parser("register", help="Add or update an entry in ecosystem-registry.json or SharedLibraries libraries.json (UTF-8 no-BOM)")
    p_reg.add_argument("--target", choices=["registry", "libraries"], default="registry", help="Target manifest (default: registry)")
    p_reg.add_argument("--section", choices=["apps", "services", "toolchains", "paths"], help="Registry section (required when --target registry)")
    p_reg.add_argument("--key", required=True, help="camelCase key (registry) or library id (libraries)")
    p_reg.add_argument("--field", action="append", help="Object field key=value (repeatable; safe in PowerShell)")
    p_reg.add_argument("--value", help="Plain string value (for toolchains or paths)")
    p_reg.add_argument("--value-json", help="Raw JSON value")
    p_reg.add_argument("--allow-port-conflict", action="store_true", help="Allow registering a port already in use")

    args = parser.parse_args()
    reg_path = pathlib.Path(args.registry)
    lib_path = pathlib.Path(args.libraries)
    bin_dir = pathlib.Path(args.bin_dir)

    if args.command == "search":
        q = " ".join(args.query)
        res = search_ecosystem(q, reg_path, lib_path, bin_dir)
        print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else render_search_text(res))
        return 0

    if args.command == "ports":
        ports = extract_ports(read_json(reg_path))
        if args.json:
            print(json.dumps({"ports": ports}, indent=2))
        else:
            for p in ports:
                extra = f" ({p['url']})" if p.get("url") else ""
                print(f"{p['port']:>5}  {p['source']}{extra}")
        return 0

    if args.command == "register":
        try:
            out = register_entry(args)
        except Exception as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
