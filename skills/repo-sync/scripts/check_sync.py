#!/usr/bin/env python3
"""Deterministic repository sync, doc-staleness, interconnectedness, and Agents Framework parity checker.

Zero third-party dependencies (Python 3 standard library only).
"""

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.request

_ECO_SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "ecosystem" / "scripts"
if str(_ECO_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_ECO_SCRIPTS))

from ecosystem_common import resolve_framework_home  # noqa: E402


RAW_GITHUB_BASE = "https://raw.githubusercontent.com/Mostakim2005/agent-framework/main"
PLACEHOLDER_PREFIXES = ("src/path/", "path/to/", "tests/feature.test.", "fileA", "fileB")
LEGACY_DSL_RE = re.compile(
    r"^### \[(FEATURE|WISHLIST|SUBSYSTEM|FLOW|DECISION|TRAP): [^\]]+\]\s*\|\s*Aliases:"
)
COLON_ANCHOR_RE = re.compile(
    r"`([^`\n]+?\.[A-Za-z0-9_+-]+)\s*::\s*([A-Za-z_][A-Za-z0-9_.:$]*)`"
    r"|`([^`\n]+?\.[A-Za-z0-9_+-]+)`\s*::\s*`([A-Za-z_][A-Za-z0-9_.:$]*)`"
)


def run_git(root: pathlib.Path, args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return proc.returncode, proc.stdout.strip()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def resolve_templates_source(explicit_dir: str | None, fetch_github: bool) -> dict:
    candidates = []
    if explicit_dir:
        candidates.append(pathlib.Path(explicit_dir))
    fw_templates = resolve_framework_home() / "templates"
    candidates.append(fw_templates)
    candidates.append(pathlib.Path.home() / ".agent-framework" / "templates")
    candidates.append(pathlib.Path.home() / ".agent-templates" / "templates")
    for c in candidates:
        if c.is_dir() and (c / "validate-repo.py").is_file():
            return {"mode": "local", "path": str(c), "dir": c}
    if fetch_github:
        return {"mode": "github", "path": RAW_GITHUB_BASE, "dir": None}
    return {"mode": "none", "path": str(fw_templates), "dir": None}


def read_template_bytes(src: dict, rel_name: str) -> bytes | None:
    if src["mode"] == "local" and src["dir"] is not None:
        p = src["dir"] / rel_name
        return p.read_bytes() if p.is_file() else None
    if src["mode"] == "github":
        url = f"{RAW_GITHUB_BASE}/templates/{rel_name}"
        try:
            with urllib.request.urlopen(url, timeout=8) as resp:
                if resp.status == 200:
                    return resp.read()
        except Exception:
            return None
    return None


def check_git_drift(root: pathlib.Path, threshold: int) -> dict:
    rc, _ = run_git(root, ["rev-parse", "--is-inside-work-tree"])
    if rc != 0:
        return {
            "is_git_repo": False,
            "non_doc_commits_since_docs": 0,
            "on_release_tag": False,
            "current_tags": [],
            "latest_tag": None,
            "changed_files_since_docs": [],
            "needs_doc_sync": False,
            "reason": "Not a git repository.",
        }

    _, head_tags_raw = run_git(root, ["tag", "--points-at", "HEAD"])
    current_tags = [t.strip() for t in head_tags_raw.splitlines() if t.strip()]
    release_tags = [t for t in current_tags if re.match(r"^v?\d+\.\d+", t)]

    _, latest_tag = run_git(root, ["describe", "--tags", "--abbrev=0"])
    latest_tag = latest_tag or None

    _, last_doc_sha = run_git(
        root, ["log", "-n", "1", "--format=%H", "--", "docs/", "README.md", "AGENTS.md"]
    )
    if last_doc_sha:
        _, count_raw = run_git(root, ["rev-list", "--count", f"{last_doc_sha}..HEAD"])
        non_doc_commits = int(count_raw) if count_raw.isdigit() else 0
        _, changed_raw = run_git(root, ["diff", "--name-only", f"{last_doc_sha}..HEAD"])
    else:
        _, count_raw = run_git(root, ["rev-list", "--count", "HEAD"])
        non_doc_commits = int(count_raw) if count_raw.isdigit() else 0
        _, changed_raw = run_git(root, ["ls-files"])

    changed_files = [
        f.strip()
        for f in changed_raw.splitlines()
        if f.strip()
        and not f.startswith(("docs/", ".ci-logs/", ".ci-report/"))
        and f not in {"README.md", "AGENTS.md"}
    ]

    reasons = []
    if release_tags and non_doc_commits > 0:
        reasons.append(f"Release tag ({', '.join(release_tags)}) bumped with {non_doc_commits} commit(s) since last doc update")
    if non_doc_commits >= threshold:
        reasons.append(f"{non_doc_commits} non-doc commit(s) piled up since last doc update (threshold: {threshold})")

    return {
        "is_git_repo": True,
        "last_doc_commit": last_doc_sha[:8] if last_doc_sha else None,
        "non_doc_commits_since_docs": non_doc_commits,
        "on_release_tag": bool(release_tags),
        "current_tags": current_tags,
        "latest_tag": latest_tag,
        "changed_files_since_docs": changed_files[:40],
        "changed_files_total": len(changed_files),
        "needs_doc_sync": bool(reasons),
        "reason": "; ".join(reasons) if reasons else "Docs are within commit/tag threshold.",
    }


def check_interconnectedness(root: pathlib.Path) -> dict:
    broken_anchors = []
    missing_scripts = []
    warnings = []
    checked_anchors = 0

    docs_dir = root / "docs"
    doc_files = sorted(docs_dir.rglob("*.md")) if docs_dir.is_dir() else []
    scan_targets = list(doc_files)
    if (root / "AGENTS.md").is_file():
        scan_targets.append(root / "AGENTS.md")

    file_cache = {}
    for md_path in scan_targets:
        rel = md_path.relative_to(root).as_posix()
        in_fence = False
        for idx, line in enumerate(md_path.read_text(encoding="utf-8", errors="replace").splitlines()):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for cm in COLON_ANCHOR_RE.finditer(line):
                f_path = (cm.group(1) or cm.group(3)).strip().replace("\\", "/")
                sym = (cm.group(2) or cm.group(4)).strip()
                if f_path.startswith(PLACEHOLDER_PREFIXES) or any(ch in f_path for ch in "<>[]*%$"):
                    continue
                checked_anchors += 1
                target = root / f_path
                if not target.is_file():
                    broken_anchors.append(f"{rel}:{idx + 1} missing file '{f_path}'")
                    continue
                if f_path not in file_cache:
                    file_cache[f_path] = target.read_text(encoding="utf-8", errors="replace")
                body = file_cache[f_path]
                for part in [p for p in re.split(r"(?:\.|::)+", sym) if p]:
                    if part not in body:
                        broken_anchors.append(f"{rel}:{idx + 1} missing symbol '{part}' in '{f_path}'")

    # Check package.json scripts referenced in AGENTS.md
    pkg_path = root / "package.json"
    if pkg_path.is_file() and (root / "AGENTS.md").is_file():
        try:
            pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
            scripts = set((pkg.get("scripts") or {}).keys())
            agents_text = (root / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"`npm run ([A-Za-z0-9:_-]+)`", agents_text):
                sname = m.group(1)
                if sname not in scripts:
                    missing_scripts.append(f"AGENTS.md references 'npm run {sname}', missing from package.json")
        except Exception as exc:
            warnings.append(f"Could not parse package.json: {exc}")

    # Check Run & Recover / RUNBOOK script references in AGENTS.md and docs/RUNBOOK.md
    for md_rel in ("AGENTS.md", "docs/RUNBOOK.md"):
        md_file = root / md_rel
        if not md_file.is_file():
            continue
        in_fence = False
        for idx, line in enumerate(md_file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or any(marker in line for marker in ("[e.g.,", "[path/", "<")):
                continue
            for m in re.finditer(r"`\.\\([A-Za-z0-9_.-]+\.(?:bat|ps1))`", line):
                rel_script = m.group(1)
                if not (root / rel_script).is_file():
                    missing_scripts.append(f"{md_rel}:{idx} references '.\\{rel_script}', file not found")
            for m in re.finditer(r"\bpython(?:3)?\s+(?:\.\\|\./)?(scripts/[A-Za-z0-9_.-]+\.py)\b", line):
                rel_py = m.group(1)
                if not (root / rel_py).is_file():
                    missing_scripts.append(f"{md_rel}:{idx} references '{rel_py}', file not found")

    # Check pyproject.toml [project.scripts] vs `uv run <cmd>` in AGENTS.md / docs/RUNBOOK.md
    pyproject_path = root / "pyproject.toml"
    if pyproject_path.is_file():
        try:
            import tomllib  # Python 3.11+
            py_data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
            py_scripts = set((py_data.get("project", {}) or {}).get("scripts", {}).keys())
            dev_runners = {"pytest", "ruff", "mypy", "pyright", "python", "python3", "pip-audit", "playwright", "uvicorn", "fastapi"}
            if py_scripts:
                for md_rel in ("AGENTS.md", "docs/RUNBOOK.md"):
                    md_file = root / md_rel
                    if not md_file.is_file():
                        continue
                    md_txt = md_file.read_text(encoding="utf-8", errors="replace")
                    for m in re.finditer(r"`uv run ([A-Za-z0-9_.-]+)\b", md_txt):
                        cmd_name = m.group(1)
                        if cmd_name not in py_scripts and cmd_name not in dev_runners:
                            missing_scripts.append(f"{md_rel} references 'uv run {cmd_name}', missing from pyproject.toml [project.scripts]")
        except Exception as exc:
            warnings.append(f"Could not parse pyproject.toml: {exc}")

    # Check core docs existence
    expected_docs = ["docs/PRODUCT.md", "docs/DECISIONS_AND_TRAPS.md", "docs/ARCHITECTURE.md"]
    missing_docs = [d for d in expected_docs if not (root / d).is_file()]

    # Ops-kit milestone advisory (non-blocking warning)
    ops_kit_advisory = []
    has_runbook = (root / "docs" / "RUNBOOK.md").is_file()
    has_doctor = (root / "scripts" / "doctor.py").is_file() or (root / "doctor.py").is_file()
    has_code_dir = any((root / d).is_dir() for d in ("src", "app", "packages", "plugin"))
    if has_runbook and not has_doctor:
        ops_kit_advisory.append("docs/RUNBOOK.md exists without scripts/doctor.py — consider adding starter templates/doctor.py via ops-kit")
    if not has_runbook and has_code_dir:
        ops_kit_advisory.append("Code directory present without docs/RUNBOOK.md — run ops-kit at your first workable milestone or vX.Y.Z tag")

    if has_code_dir and not (root / ".gitnexus").is_dir():
        warnings.append("Code directory present without local .gitnexus index — run 'gitnexus analyze' if using GitNexus MCP")

    # Check THIRD_PARTY_NOTICES.md if manifests declare dependencies
    if any((root / m).is_file() for m in ("package.json", "pyproject.toml", "Cargo.toml", "go.mod")):
        if not (root / "THIRD_PARTY_NOTICES.md").is_file():
            warnings.append("Dependency manifest present without THIRD_PARTY_NOTICES.md")

    # Detect temporary/ephemeral docs (TEMP_*.md, HANDOVER.md) at repo root or under docs/
    temp_docs = []
    scan_dirs = [root]
    if (root / "docs").is_dir():
        scan_dirs.append(root / "docs")
    for sdir in scan_dirs:
        for cand in sorted(sdir.iterdir()):
            if not cand.is_file():
                continue
            upper_name = cand.name.upper()
            if upper_name == "HANDOVER.MD" or (upper_name.startswith("TEMP_") and cand.suffix.lower() == ".md"):
                rel_temp = cand.relative_to(root).as_posix()
                temp_docs.append(rel_temp)
                if upper_name.startswith("TEMP_SYNC_"):
                    warnings.append(f"Unprocessed cross-repo sync inbox note: {rel_temp} (review with user, fold into docs/, then delete)")
                else:
                    warnings.append(f"Temporary doc present: {rel_temp} (fold durable facts into docs/, verify no loss/staleness, then delete)")

    return {
        "checked_anchors": checked_anchors,
        "broken_anchors": broken_anchors,
        "missing_scripts": missing_scripts,
        "missing_docs": missing_docs,
        "temp_docs": temp_docs,
        "ops_kit_advisory": ops_kit_advisory,
        "warnings": warnings,
    }


def check_template_parity(root: pathlib.Path, tpl_src: dict) -> dict:
    outdated_helpers = []
    missing_helpers = []
    legacy_patterns = []
    structural_gaps = []

    _, remote_out = run_git(root, ["remote", "-v"])
    has_remote = bool(remote_out.strip())

    # Compare exact helper scripts against canonical Agents Framework templates
    for helper in ("validate-repo.py", "report-ci-failure.py"):
        local_file = root / "scripts" / helper
        tpl_bytes = read_template_bytes(tpl_src, helper)
        if not local_file.is_file():
            missing_helpers.append(f"scripts/{helper}")
        elif tpl_bytes is not None and sha256_bytes(local_file.read_bytes()) != sha256_bytes(tpl_bytes):
            outdated_helpers.append(f"scripts/{helper} differs from {tpl_src['mode']} template")

    if has_remote:
        if not (root / ".github" / "workflows" / "ci.yml").is_file():
            structural_gaps.append("Git remote configured, but missing .github/workflows/ci.yml")
    else:
        if not (root / "local-ci.ps1").is_file():
            structural_gaps.append("Local-only repo (no remote) missing local-ci.ps1")

    if not (root / "AGENTS.md").is_file():
        structural_gaps.append("Missing root AGENTS.md")
    else:
        agents_text = (root / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
        if "Run & Recover" not in agents_text:
            structural_gaps.append("Root AGENTS.md missing Section 1 'Run & Recover' quickstart block")
        if "DIAGRAMS.md" in agents_text:
            legacy_patterns.append("AGENTS.md references deprecated 'DIAGRAMS.md' instead of 'docs/diagrams/'")

    if (root / "docs" / "DIAGRAMS.md").is_file():
        legacy_patterns.append("Legacy docs/DIAGRAMS.md exists (migrate to docs/diagrams/overview.md)")

    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for md in sorted(docs_dir.rglob("*.md")):
            rel = md.relative_to(root).as_posix()
            text = md.read_text(encoding="utf-8", errors="replace")
            for idx, line in enumerate(text.splitlines(), start=1):
                if LEGACY_DSL_RE.match(line):
                    legacy_patterns.append(f"{rel}:{idx} uses legacy '[TYPE: Slug] | Aliases:' header DSL")
                    break
            if "DIAGRAMS.md" in text:
                legacy_patterns.append(f"{rel} references deprecated 'DIAGRAMS.md' instead of 'docs/diagrams/'")

    return {
        "templates_source": tpl_src["mode"],
        "templates_location": tpl_src["path"],
        "has_remote": has_remote,
        "missing_helpers": missing_helpers,
        "outdated_helpers": outdated_helpers,
        "legacy_patterns": legacy_patterns,
        "structural_gaps": structural_gaps,
    }


def render_markdown(report: dict) -> str:
    git_d = report["git_drift"]
    inter = report["interconnectedness"]
    tpl = report["template_parity"]

    lines = [
        f"# Repo Sync & Parity Check (`{report['repo_name']}`)",
        f"- **Timestamp:** {report['timestamp']}",
        f"- **Needs Doc Sync:** `{'YES' if report['needs_attention'] else 'NO'}`",
        "",
        "## 1. Git Drift (Code vs. Docs)",
        f"- **Last Doc Commit:** `{git_d.get('last_doc_commit') or 'none'}`",
        f"- **Non-Doc Commits Since Docs:** `{git_d.get('non_doc_commits_since_docs', 0)}`",
        f"- **Release Tag on HEAD:** `{', '.join(git_d.get('current_tags', [])) or 'none'}` (Latest: `{git_d.get('latest_tag') or 'none'}`)",
        f"- **Assessment:** {git_d.get('reason')}",
    ]
    if git_d.get("changed_files_since_docs"):
        lines.append(f"- **Changed Files Since Last Doc Update ({git_d['changed_files_total']}):** " + ", ".join(f"`{f}`" for f in git_d["changed_files_since_docs"][:12]))

    lines.extend([
        "",
        "## 2. Interconnectedness",
        f"- **Symbol Anchors Checked:** `{inter['checked_anchors']}` | **Broken:** `{len(inter['broken_anchors'])}`",
        f"- **Missing Docs:** `{', '.join(inter['missing_docs']) or 'none'}`",
        f"- **Missing Script Refs:** `{len(inter['missing_scripts'])}`",
        f"- **Temporary / Sync Docs:** `{', '.join(inter.get('temp_docs', [])) or 'none'}`",
    ])
    for item in [*inter["broken_anchors"], *inter["missing_scripts"], *inter.get("ops_kit_advisory", []), *inter["warnings"]]:
        lines.append(f"  - {item}")

    lines.extend([
        "",
        "## 3. Agents Framework Standard Parity",
        f"- **Template Source:** `{tpl['templates_source']}` (`{tpl['templates_location']}`)",
        f"- **Missing Helpers:** `{', '.join(tpl['missing_helpers']) or 'none'}`",
        f"- **Outdated Helpers:** `{len(tpl['outdated_helpers'])}`",
        f"- **Legacy Patterns:** `{len(tpl['legacy_patterns'])}`",
        f"- **Structural Gaps:** `{len(tpl['structural_gaps'])}`",
    ])
    for item in [*tpl["outdated_helpers"], *tpl["legacy_patterns"], *tpl["structural_gaps"]]:
        lines.append(f"  - {item}")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check repo doc staleness, interconnectedness, and Agents Framework parity.")
    parser.add_argument("--repo", default=".", help="Target repository path (default: current directory)")
    parser.add_argument("--threshold", type=int, default=5, help="Non-doc commit threshold before flagging doc sync (default: 5)")
    parser.add_argument("--templates-dir", help="Explicit path to .agent-framework/templates")
    parser.add_argument("--fetch-github", action="store_true", help="Fallback to raw GitHub templates if local .agent-framework is absent")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any drift, broken link, or template gap is detected")
    args = parser.parse_args()

    root = pathlib.Path(args.repo).resolve()
    tpl_src = resolve_templates_source(args.templates_dir, args.fetch_github)
    git_drift = check_git_drift(root, args.threshold)
    inter = check_interconnectedness(root)
    tpl = check_template_parity(root, tpl_src)

    needs_attention = bool(
        git_drift["needs_doc_sync"]
        or inter["broken_anchors"]
        or inter["missing_scripts"]
        or inter["missing_docs"]
        or inter.get("temp_docs")
        or tpl["missing_helpers"]
        or tpl["outdated_helpers"]
        or tpl["legacy_patterns"]
        or tpl["structural_gaps"]
    )

    report = {
        "repo_name": root.name,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "needs_attention": needs_attention,
        "git_drift": git_drift,
        "interconnectedness": inter,
        "template_parity": tpl,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))

    if args.strict and needs_attention:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
