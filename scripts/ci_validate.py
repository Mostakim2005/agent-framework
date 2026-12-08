#!/usr/bin/env python3
"""Dynamic repository validator for Agents Framework (local + CI parity)."""

from __future__ import annotations

import json
import pathlib
import py_compile
import re
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent


def git_tracked_files() -> list[pathlib.Path]:
    out = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True)
    return [ROOT / line for line in out.splitlines() if line.strip()]


def load_manifest() -> dict:
    manifest_path = ROOT / "sync-manifest.json"
    if manifest_path.is_file():
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    return {}


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    manifest = load_manifest()

    for req in (
        "README.md",
        "AGENTS.md",
        "AUDITS.md",
        "UIUX.md",
        "LICENSE",
        ".gitignore",
        "sync-manifest.json",
        "sync-all.ps1",
        "run-sync.bat",
        "run-extract.bat",
        "templates/PRODUCT.md",
        "templates/ARCHITECTURE.md",
        "templates/DECISIONS_AND_TRAPS.md",
        "templates/diagrams/overview.md",
        "templates/RUNBOOK.md",
        "templates/PROJECT_AGENTS.md",
        "templates/ci.yml",
        "templates/local-ci.ps1",
        "templates/validate-repo.py",
        "templates/report-ci-failure.py",
        "templates/doctor.py",
        "templates/doctor.bat",
    ):
        if not (ROOT / req).is_file():
            errors.append(f"Missing required file: {req}")

    agents_path = ROOT / "AGENTS.md"
    agents_text = agents_path.read_text(encoding="utf-8") if agents_path.is_file() else ""
    if agents_path.is_file():
        agents_bytes = agents_path.stat().st_size
        fw = manifest.get("framework", {})
        warn_kb = fw.get("agents_md_warn_kb", 12)
        max_kb = fw.get("agents_md_max_kb", 18)
        if agents_bytes > max_kb * 1024:
            errors.append(f"AGENTS.md exceeds hard context budget ({agents_bytes} B > {max_kb} KB)")
        elif agents_bytes > warn_kb * 1024:
            warnings.append(f"AGENTS.md exceeds soft context budget ({agents_bytes} B > {warn_kb} KB)")

        leaks = sorted(set(re.findall(r"ask_question|generative_ui|/grill-me|IsDaemon=true", agents_text)))
        if leaks:
            errors.append(f"AGENTS.md contains harness-specific tool literal(s): {', '.join(leaks)}")

    for path in git_tracked_files():
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT).as_posix()
        name_upper = path.name.upper()

        if " " in path.name:
            errors.append(f"Filename contains spaces: {rel}")

        if (
            name_upper == "HANDOVER.MD"
            or (name_upper.startswith("TEMP_") and path.suffix.lower() == ".md")
            or path.name == ".env"
            or path.name.startswith(".env.")
            or path.name == "CLAUDE.md"
            or rel.startswith(".claude/")
        ):
            errors.append(f"Disposable, secret, or blocked file committed to git: {rel}")

        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"UTF-8 BOM detected (must be UTF-8 without BOM): {rel}")

        try:
            decoded = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"Invalid UTF-8 encoding in {rel}: {exc}")
            continue

        if path.suffix.lower() == ".ps1":
            non_ascii = [i + 1 for i, line in enumerate(decoded.splitlines()) if any(ord(c) > 127 for c in line)]
            if non_ascii:
                errors.append(
                    f"{rel} contains non-ASCII characters on line(s) {non_ascii[:5]} (breaks Windows PowerShell 5.1 without BOM)"
                )

        if path.suffix.lower() == ".py":
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(f"Python syntax error in {rel}: {exc}")

        if path.suffix.lower() == ".json" and decoded.strip():
            try:
                json.loads(decoded)
            except Exception as exc:
                errors.append(f"Invalid JSON in {rel}: {exc}")

    for yml in (ROOT / ".github/workflows/ci.yml", ROOT / "templates/ci.yml"):
        if yml.is_file():
            try:
                yaml.safe_load(yml.read_text(encoding="utf-8"))
            except Exception as exc:
                errors.append(f"Invalid YAML in {yml.relative_to(ROOT).as_posix()}: {exc}")

    legacy_bullet_re = re.compile(r"^\s*[-*]\s+`[^`\n]+?\.[A-Za-z0-9_+-]+`\s*->\s*`")
    for md_path in (
        ROOT / "templates/PRODUCT.md",
        ROOT / "templates/ARCHITECTURE.md",
        ROOT / "templates/DECISIONS_AND_TRAPS.md",
        ROOT / "templates/diagrams/overview.md",
    ):
        if not md_path.is_file():
            continue
        in_fence = False
        for idx, line in enumerate(md_path.read_text(encoding="utf-8").splitlines()):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if not in_fence and legacy_bullet_re.match(line):
                errors.append(
                    f"{md_path.relative_to(ROOT).as_posix()}:{idx + 1} uses legacy '->' code anchor instead of '::'"
                )

    product_path = ROOT / "templates/PRODUCT.md"
    if product_path.is_file() and "**Verified By:**" not in product_path.read_text(encoding="utf-8"):
        errors.append("templates/PRODUCT.md is missing '**Verified By:**' test anchor field")

    skill_mds = sorted((ROOT / "skills").glob("*/SKILL.md")) + sorted(
        (ROOT / "plugins").glob("*/skills/*/SKILL.md")
    )
    if not skill_mds:
        errors.append("No SKILL.md files discovered under skills/ or plugins/")

    pack_members: set[str] = set()
    for items in (manifest.get("packs") or {}).values():
        pack_members.update(items or [])

    plugin_gateways: dict[str, tuple[str, str, str]] = {}
    for plugin_json in sorted((ROOT / "plugins").glob("*/plugin.json")):
        try:
            pdata = json.loads(plugin_json.read_text(encoding="utf-8"))
        except Exception:
            continue
        gw = str((pdata or {}).get("gatewaySkill") or "").strip()
        if gw:
            pname = plugin_json.parent.name
            gw_rel = f"plugins/{pname}/skills/{gw}/SKILL.md"
            gw_path = ROOT / gw_rel
            gw_text = gw_path.read_text(encoding="utf-8") if gw_path.is_file() else ""
            if not gw_path.is_file():
                errors.append(f"Plugin '{pname}' gatewaySkill missing: {gw_rel}")
            plugin_gateways[pname] = (gw, gw_rel, gw_text)

    for skill_md in skill_mds:
        rel = skill_md.relative_to(ROOT).as_posix()
        expected_name = skill_md.parent.name
        text = skill_md.read_text(encoding="utf-8")

        fm_match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
        if not fm_match:
            errors.append(f"{rel} missing valid YAML frontmatter block")
            continue
        try:
            fm = yaml.safe_load(fm_match.group(1))
        except Exception as exc:
            errors.append(f"{rel} invalid YAML frontmatter: {exc}")
            continue

        if not isinstance(fm, dict) or fm.get("name") != expected_name:
            got = fm.get("name") if isinstance(fm, dict) else None
            errors.append(f"{rel} frontmatter name '{got}' must match directory '{expected_name}'")
        desc = fm.get("description") if isinstance(fm, dict) else ""
        if not isinstance(desc, str) or len(desc.strip()) < 20:
            errors.append(f"{rel} frontmatter description is missing or too short")
        elif "do not" not in desc.lower() and "not for" not in desc.lower():
            warnings.append(f"{rel} description has no negative trigger boundary ('Do NOT' / 'Not for')")

        if rel.startswith("skills/") and pack_members and expected_name not in pack_members:
            errors.append(f"Core skill '{expected_name}' is not assigned to any pack in sync-manifest.json")

        if skill_md.stat().st_size > 6500 and not (skill_md.parent / "references").is_dir():
            warnings.append(f"{rel} exceeds 6.5 KB ({skill_md.stat().st_size} B) without a references/ folder")

        parts = rel.split("/")
        gw_entry = plugin_gateways.get(parts[1]) if rel.startswith("plugins/") and len(parts) >= 4 else None
        if gw_entry and expected_name != gw_entry[0]:
            if gw_entry[2] and expected_name not in gw_entry[2]:
                errors.append(f"Plugin '{parts[1]}' gateway ({gw_entry[1]}) missing route for: {expected_name}")
        elif agents_text and (rel not in agents_text and expected_name not in agents_text):
            errors.append(f"Discovered skill not referenced in AGENTS.md: {rel}")

    # Manifest v2 harness schema + harnesses/*.md overlay budget checks
    fw = manifest.get("framework", {})
    overlay_warn_kb = fw.get("harness_overlay_warn_kb", 3)
    overlay_max_kb = fw.get("harness_overlay_max_kb", 5)
    max_kb = fw.get("agents_md_max_kb", 18)
    required_caps = {
        "structured_question",
        "multi_select_question",
        "inline_html_ui",
        "slash_commands",
        "native_plugins",
        "sidecar_ui",
        "skills_discovery",
        "mcp",
        "background_daemon_flag",
    }
    valid_mcp_formats = {"antigravity_json", "opencode_json", "codex_toml", "standard_mcp_json", "none"}
    seen_ids: set[str] = set()
    for h_name, h_cfg in (manifest.get("harnesses") or {}).items():
        if not isinstance(h_cfg, dict):
            errors.append(f"sync-manifest.json harness '{h_name}' must be an object")
            continue
        h_id = h_cfg.get("id")
        if not isinstance(h_id, str) or not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", h_id):
            errors.append(f"sync-manifest.json harness '{h_name}' has invalid kebab-case id: {h_id!r}")
        elif h_id in seen_ids:
            errors.append(f"sync-manifest.json duplicate harness id: {h_id!r}")
        else:
            seen_ids.add(h_id)
        if not h_cfg.get("agents_target"):
            errors.append(f"sync-manifest.json harness '{h_name}' missing agents_target")
        if h_cfg.get("agents_sync_mode") not in {"link", "compile"}:
            errors.append(f"sync-manifest.json harness '{h_name}' invalid agents_sync_mode: {h_cfg.get('agents_sync_mode')!r}")
        if h_cfg.get("plugin_sync_mode") not in {"native", "skills_only", "none"}:
            errors.append(f"sync-manifest.json harness '{h_name}' invalid plugin_sync_mode: {h_cfg.get('plugin_sync_mode')!r}")
        qfile = h_cfg.get("quirks_file")
        if not isinstance(qfile, str) or not (ROOT / qfile).is_file():
            errors.append(f"sync-manifest.json harness '{h_name}' missing quirks_file: {qfile!r}")
        caps = h_cfg.get("capabilities")
        if not isinstance(caps, dict) or not required_caps.issubset(caps.keys()):
            missing = sorted(required_caps - set(caps.keys())) if isinstance(caps, dict) else sorted(required_caps)
            errors.append(f"sync-manifest.json harness '{h_name}' missing capability key(s): {', '.join(missing)}")
        mcp_cfg = h_cfg.get("mcp")
        if not isinstance(mcp_cfg, dict) or mcp_cfg.get("format") not in valid_mcp_formats:
            errors.append(f"sync-manifest.json harness '{h_name}' invalid mcp.format: {mcp_cfg!r}")

    max_overlay_bytes = 0
    for overlay in sorted((ROOT / "harnesses").glob("*.md")):
        raw_ov = overlay.read_bytes()
        if raw_ov.startswith(b"\xef\xbb\xbf"):
            errors.append(f"harnesses/{overlay.name} contains forbidden UTF-8 BOM")
        if overlay.name == "_template.md":
            continue
        ov_bytes = len(raw_ov)
        if ov_bytes > max_overlay_bytes:
            max_overlay_bytes = ov_bytes
        if ov_bytes > overlay_max_kb * 1024:
            errors.append(f"harnesses/{overlay.name} exceeds max overlay budget ({ov_bytes} B > {overlay_max_kb} KB)")
        elif ov_bytes > overlay_warn_kb * 1024:
            warnings.append(f"harnesses/{overlay.name} exceeds soft overlay budget ({ov_bytes} B > {overlay_warn_kb} KB)")

    if agents_path.is_file() and max_overlay_bytes > 0:
        combined_bytes = agents_path.stat().st_size + max_overlay_bytes
        if combined_bytes > max_kb * 1024:
            errors.append(
                f"AGENTS.md + largest harness overlay ({combined_bytes} B) exceeds agents_md_max_kb ({max_kb} KB)"
            )

    for w in warnings:
        print(f"[WARN] {w}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    print(
        f"All template, UTF-8 no-BOM, ASCII PowerShell, YAML, JSON, py_compile, and {len(skill_mds)} skill frontmatter checks passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
