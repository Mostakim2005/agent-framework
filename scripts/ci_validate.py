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


def find_duplicate_directives(root: pathlib.Path = ROOT) -> list[str]:
    files: list[pathlib.Path] = []
    agents_md = root / "AGENTS.md"
    if agents_md.is_file():
        files.append(agents_md)
    harnesses_dir = root / "harnesses"
    if harnesses_dir.is_dir():
        for p in sorted(harnesses_dir.glob("*.md")):
            if p.name != "_template.md":
                files.append(p)
    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for p in sorted(skills_dir.rglob("*.md")):
            rel_parts = p.relative_to(root).parts
            if len(rel_parts) >= 2 and rel_parts[1] == "last30days":
                continue
            files.append(p)

    seen: dict[str, set[str]] = {}
    trans = str.maketrans({ch: " " for ch in "`*_>#|[]()"})
    for path in files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) == 3:
                text = parts[2]
        in_fence = False
        rel = path.relative_to(root).as_posix()
        for raw in text.splitlines():
            stripped = raw.strip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or not stripped:
                continue
            if re.match(r"^\|?[\s:|-]+\|?$", stripped):
                continue
            norm = raw.lower().translate(trans)
            norm = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", norm)
            norm = re.sub(r"\s+", " ", norm).strip()
            if len(norm) < 80:
                continue
            seen.setdefault(norm, set()).add(rel)

    dup_warnings: list[str] = []
    for norm, paths in sorted(seen.items()):
        if len(paths) >= 2:
            dup_warnings.append(
                f"Duplicate directive in {', '.join(sorted(paths))}: '{norm[:90]}...'"
            )
    return dup_warnings


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    manifest = load_manifest()

    for req in (
        "README.md",
        "AGENTS.md",
        "docs/ARCHITECTURE.md",
        "docs/DECISIONS_AND_TRAPS.md",
        "skills/code-audit/references/AUDITS.md",
        "skills/uiux-audit/references/UIUX.md",
        "inventory/skills.json",
        "inventory/plugins.json",
        "inventory/project-types.json",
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

    skill_mds = (
        sorted((ROOT / "skills").glob("*/SKILL.md"))
        + sorted((ROOT / "plugins").glob("*/skills/*/SKILL.md"))
        + sorted((ROOT / "project-skills").glob("*/SKILL.md"))
    )
    if not skill_mds:
        errors.append("No SKILL.md files discovered under skills/, plugins/, or project-skills/")

    inv_skills_path = ROOT / "inventory/skills.json"
    inv_skill_ids: set[str] = set()
    if inv_skills_path.is_file():
        try:
            inv_data = json.loads(inv_skills_path.read_text(encoding="utf-8"))
            for item in inv_data.get("skills") or []:
                if isinstance(item, dict) and item.get("id"):
                    inv_skill_ids.add(str(item["id"]))
                    if item.get("status") == "active" and item.get("kind") in {"own", "plugin", "project"}:
                        p_rel = str(item.get("path") or "")
                        if not p_rel or not (ROOT / p_rel / "SKILL.md").is_file():
                            errors.append(f"inventory/skills.json active {item.get('kind')} skill '{item['id']}' missing SKILL.md at {p_rel}")
        except Exception as exc:
            errors.append(f"inventory/skills.json invalid JSON: {exc}")

    inv_pt_path = ROOT / "inventory/project-types.json"
    if inv_pt_path.is_file():
        try:
            pt_data = json.loads(inv_pt_path.read_text(encoding="utf-8"))
            for pt_name, pt_cfg in (pt_data.get("types") or {}).items():
                for sk in (pt_cfg or {}).get("skills") or []:
                    if not (ROOT / "project-skills" / sk / "SKILL.md").is_file():
                        errors.append(f"inventory/project-types.json type '{pt_name}' references missing project-skills/{sk}/SKILL.md")
        except Exception as exc:
            errors.append(f"inventory/project-types.json invalid JSON: {exc}")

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

        if inv_skill_ids and expected_name not in inv_skill_ids:
            errors.append(f"Skill '{expected_name}' ({rel}) is missing from inventory/skills.json")

        parts = rel.split("/")
        gw_entry = plugin_gateways.get(parts[1]) if rel.startswith("plugins/") and len(parts) >= 4 else None
        if gw_entry and expected_name != gw_entry[0]:
            if gw_entry[2] and expected_name not in gw_entry[2]:
                errors.append(f"Plugin '{parts[1]}' gateway ({gw_entry[1]}) missing route for: {expected_name}")
        elif rel.startswith("skills/") and agents_text and (rel not in agents_text and expected_name not in agents_text):
            errors.append(f"Discovered skill not referenced in AGENTS.md: {rel}")

    # Mechanical stale-reference guard (forbid deleted overlay/legacy paths in active docs & skills)
    forbidden_legacy_tokens = (
        "harnesses/<id>.md",
        "harnesses/*.md",
        "harnesses/antigravity.md",
        "-CompileOverlays",
        "game-development/skills",
    )
    checked_mds = (
        [ROOT / "AGENTS.md", ROOT / "README.md", ROOT / "docs" / "RUNBOOK.md"]
        + sorted((ROOT / "skills").rglob("*.md"))
        + sorted((ROOT / "plugins").rglob("*.md"))
        + sorted((ROOT / "project-skills").rglob("*.md"))
    )
    for md_file in checked_mds:
        if not md_file.is_file():
            continue
        md_text = md_file.read_text(encoding="utf-8", errors="ignore")
        rel_md = md_file.relative_to(ROOT).as_posix()
        for tok in forbidden_legacy_tokens:
            if tok in md_text:
                errors.append(f"Stale legacy reference '{tok}' found in {rel_md}")

    # Manifest v2 harness schema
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
        if h_cfg.get("agents_sync_mode") not in {"link", "copy"}:
            errors.append(f"sync-manifest.json harness '{h_name}' invalid agents_sync_mode: {h_cfg.get('agents_sync_mode')!r}")
        if h_cfg.get("plugin_sync_mode") not in {"native", "skills_only", "none"}:
            errors.append(f"sync-manifest.json harness '{h_name}' invalid plugin_sync_mode: {h_cfg.get('plugin_sync_mode')!r}")
        if not isinstance(h_cfg.get("reads_agents_skills"), bool):
            errors.append(f"sync-manifest.json harness '{h_name}' missing boolean reads_agents_skills")
        hooks_cfg = h_cfg.get("hooks")
        if not isinstance(hooks_cfg, dict) or hooks_cfg.get("format") not in {"antigravity_json", "none"}:
            errors.append(f"sync-manifest.json harness '{h_name}' invalid hooks config: {hooks_cfg!r}")
        caps = h_cfg.get("capabilities")
        if not isinstance(caps, dict) or not required_caps.issubset(caps.keys()):
            missing = sorted(required_caps - set(caps.keys())) if isinstance(caps, dict) else sorted(required_caps)
            errors.append(f"sync-manifest.json harness '{h_name}' missing capability key(s): {', '.join(missing)}")
        mcp_cfg = h_cfg.get("mcp")
        if not isinstance(mcp_cfg, dict) or mcp_cfg.get("format") not in valid_mcp_formats:
            errors.append(f"sync-manifest.json harness '{h_name}' invalid mcp.format: {mcp_cfg!r}")

    # Validate project_skills distribution map if present
    project_skills = manifest.get("project_skills")
    if project_skills is not None:
        if not isinstance(project_skills, dict):
            errors.append("sync-manifest.json 'project_skills' must be an object")
        else:
            for sk_name, targets in project_skills.items():
                if not (ROOT / "skills" / sk_name / "SKILL.md").is_file():
                    errors.append(f"sync-manifest.json project_skills key '{sk_name}' has no skills/{sk_name}/SKILL.md")
                if not isinstance(targets, list) or not targets:
                    errors.append(f"sync-manifest.json project_skills['{sk_name}'] must be a non-empty list")
                    continue
                for idx, tgt in enumerate(targets):
                    if not isinstance(tgt, dict):
                        errors.append(f"sync-manifest.json project_skills['{sk_name}'][{idx}] must be an object")
                        continue
                    reg_id = tgt.get("registry_id")
                    t_path = tgt.get("path")
                    has_reg = isinstance(reg_id, str) and bool(reg_id.strip())
                    has_path = isinstance(t_path, str) and bool(t_path.strip())
                    if not (has_reg or has_path):
                        errors.append(
                            f"sync-manifest.json project_skills['{sk_name}'][{idx}] needs a non-empty 'registry_id' or 'path'"
                        )

    warnings.extend(find_duplicate_directives(ROOT))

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
