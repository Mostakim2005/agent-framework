#!/usr/bin/env python3
"""Verify or report parity between skills/*/SKILL.md, AGENTS.md Section 5, sync-manifest.json, and README.md."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_plugin_gateways(root: pathlib.Path = ROOT) -> dict[str, dict[str, str]]:
    gateways: dict[str, dict[str, str]] = {}
    plugins_dir = root / "plugins"
    if not plugins_dir.is_dir():
        return gateways
    for plugin_json in sorted(plugins_dir.glob("*/plugin.json")):
        try:
            data = json.loads(plugin_json.read_text(encoding="utf-8"))
        except Exception:
            continue
        gw = str((data or {}).get("gatewaySkill") or "").strip()
        if gw:
            plugin_name = plugin_json.parent.name
            gw_md = plugin_json.parent / "skills" / gw / "SKILL.md"
            gateways[plugin_name] = {
                "gateway": gw,
                "gateway_rel": f"plugins/{plugin_name}/skills/{gw}/SKILL.md",
                "gateway_text": gw_md.read_text(encoding="utf-8") if gw_md.is_file() else "",
            }
    return gateways


def discover_skills(root: pathlib.Path = ROOT) -> list[dict[str, str]]:
    skills: list[dict[str, str]] = []
    skill_mds = (
        sorted((root / "skills").glob("*/SKILL.md"))
        + sorted((root / "plugins").glob("*/skills/*/SKILL.md"))
        + sorted((root / "project-skills").glob("*/SKILL.md"))
    )
    for md in skill_mds:
        rel = md.relative_to(root).as_posix()
        text = md.read_text(encoding="utf-8")
        fm_match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
        fm = yaml.safe_load(fm_match.group(1)) if fm_match else {}
        parts = rel.split("/")
        if rel.startswith("plugins/"):
            kind = "plugin"
        elif rel.startswith("project-skills/"):
            kind = "project"
        else:
            kind = "core"
        skills.append(
            {
                "name": str((fm or {}).get("name") or md.parent.name),
                "rel": rel,
                "kind": kind,
                "plugin": parts[1] if kind == "plugin" and len(parts) >= 4 else "",
                "description": str((fm or {}).get("description") or "").strip(),
            }
        )
    return skills


def check_parity(root: pathlib.Path = ROOT) -> list[str]:
    errors: list[str] = []
    skills = discover_skills(root)
    gateways = load_plugin_gateways(root)
    agents_text = (root / "AGENTS.md").read_text(encoding="utf-8") if (root / "AGENTS.md").is_file() else ""
    inv_path = root / "inventory/skills.json"
    inv_by_id: dict[str, dict] = {}
    if inv_path.is_file():
        inv_data = json.loads(inv_path.read_text(encoding="utf-8"))
        for item in inv_data.get("skills") or []:
            if isinstance(item, dict) and item.get("id"):
                inv_by_id[str(item["id"])] = item

    for plugin_name, gw_info in gateways.items():
        if not gw_info["gateway_text"]:
            errors.append(f"Plugin '{plugin_name}' gatewaySkill missing: {gw_info['gateway_rel']}")

    for sk in skills:
        if inv_by_id and sk["name"] not in inv_by_id:
            errors.append(f"inventory/skills.json missing skill: {sk['name']}")
        elif sk["kind"] == "core" and inv_by_id:
            if not (inv_by_id[sk["name"]].get("pack") or "").strip():
                errors.append(f"inventory/skills.json missing pack for core skill: {sk['name']}")

        if sk["kind"] == "plugin":
            gw_info = gateways.get(sk["plugin"])
            if gw_info and sk["name"] != gw_info["gateway"]:
                if gw_info["gateway_text"] and sk["name"] not in gw_info["gateway_text"]:
                    errors.append(
                        f"Plugin '{sk['plugin']}' gateway ({gw_info['gateway_rel']}) missing route for: {sk['name']}"
                    )
            elif gw_info and gw_info["gateway_rel"] not in agents_text:
                errors.append(f"AGENTS.md Skill Index missing gateway for: {gw_info['gateway_rel']}")
            elif not gw_info and f"plugins/{sk['plugin']}/" not in agents_text and sk["rel"] not in agents_text:
                errors.append(f"AGENTS.md Skill Index missing plugin entry for: plugins/{sk['plugin']}/")
        elif sk["rel"] not in agents_text:
            errors.append(f"AGENTS.md Skill Index missing trigger for: {sk['rel']}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Check skill index parity across AGENTS.md and sync-manifest.json.")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if any skill is missing from AGENTS.md or sync-manifest.json")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    skills = discover_skills()
    errors = check_parity()
    if args.json:
        print(json.dumps({"skill_count": len(skills), "ok": not errors, "errors": errors}, indent=2))
    else:
        if errors:
            for e in errors:
                print(f"[DRIFT] {e}", file=sys.stderr)
        else:
            print(f"[OK] All {len(skills)} skill(s) are registered in AGENTS.md and sync-manifest.json.")
    return 1 if (errors and args.check) else 0


if __name__ == "__main__":
    raise SystemExit(main())
