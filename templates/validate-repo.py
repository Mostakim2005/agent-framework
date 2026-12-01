#!/usr/bin/env python3
"""Shared repository structure, UTF-8 no-BOM, doc header, cross-link, and symbol-anchor validator.

Called identically by GitHub Actions (.github/workflows/ci.yml) and local-ci.ps1.
Zero third-party dependencies (Python 3 standard library only).
"""

import json
import pathlib
import re
import subprocess
import sys


def iter_non_fenced_lines(md_file: pathlib.Path):
    in_fence = False
    lines = md_file.read_text(encoding="utf-8").splitlines()
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield idx, line, lines


def main() -> int:
    root = pathlib.Path(".")
    errors = []
    warnings = []

    tracked_proc = subprocess.run(
        ["git", "ls-files"], capture_output=True, text=True, check=False
    )
    tracked = tracked_proc.stdout.splitlines() if tracked_proc.returncode == 0 else []

    disposable_re = re.compile(
        r" - (Local )?CI Failure Report| - (Code|Security|UIUX) Audit| Preview\.html$", re.IGNORECASE
    )
    text_exts = {".json", ".md", ".yml", ".yaml", ".ps1", ".toml", ".py"}

    for rel in tracked:
        p = root / rel
        if not p.is_file():
            continue
        if rel.startswith((".ci-logs/", ".ci-report/")) or (
            p.suffix.lower() in {".md", ".html", ".htm"} and disposable_re.search(p.name)
        ):
            errors.append(f"Disposable report, preview HTML, or CI artifact committed to git: {rel}")
        if rel.startswith("docs/") and p.suffix.lower() in {".html", ".htm"}:
            errors.append(f"HTML file inside docs/ (save disposable previews to Downloads\\): {rel}")
        if p.suffix.lower() in text_exts:
            raw = p.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                errors.append(f"UTF-8 BOM detected (must be UTF-8 without BOM): {rel}")
            try:
                decoded = raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                errors.append(f"Invalid UTF-8 encoding in {rel}: {exc}")
                continue
            if p.suffix.lower() == ".json" and decoded.strip():
                try:
                    json.loads(decoded)
                except Exception as exc:
                    errors.append(f"Invalid JSON in {rel}: {exc}")

    header_re = re.compile(
        r"^### \[(FEATURE|WISHLIST|SUBSYSTEM|FLOW|DECISION|TRAP): ([^\]]+)\] \| Aliases: .+\S"
    )
    ref_re = re.compile(r"\[(FEATURE|WISHLIST|SUBSYSTEM|FLOW|DECISION|TRAP): ([^\]]+)\]")
    colon_anchor_re = re.compile(
        r"`([^`\n]+?\.[A-Za-z0-9_+-]+)\s*::\s*([A-Za-z_][A-Za-z0-9_.:$]*)`"
        r"|`([^`\n]+?\.[A-Za-z0-9_+-]+)`\s*::\s*`([A-Za-z_][A-Za-z0-9_.:$]*)`"
    )
    legacy_bullet_re = re.compile(r"^\s*[-*]\s+`([^`\n]+?\.[A-Za-z0-9_+-]+)`\s*->\s*(.+)$")
    backtick_ident_re = re.compile(r"`([A-Za-z_][A-Za-z0-9_.:$]*)`")
    placeholder_prefixes = ("src/path/", "path/to/", "tests/feature.test.", "fileA", "fileB")

    defined_ids = {}
    docs_dir = root / "docs"
    doc_files = sorted(docs_dir.rglob("*.md")) if docs_dir.is_dir() else []

    for md_path in doc_files:
        rel = md_path.as_posix()
        for idx, line, all_lines in iter_non_fenced_lines(md_path):
            if line.startswith("### ["):
                m = header_re.match(line)
                if not m:
                    errors.append(f"{rel}:{idx + 1} invalid doc header format: {line}")
                else:
                    tag_id = f"{m.group(1)}: {m.group(2)}"
                    if tag_id in defined_ids:
                        errors.append(
                            f"{rel}:{idx + 1} duplicate [{tag_id}] (already in {defined_ids[tag_id]})"
                        )
                    else:
                        defined_ids[tag_id] = f"{rel}:{idx + 1}"
                next_line = all_lines[idx + 1] if idx + 1 < len(all_lines) else ""
                if not next_line.startswith("> **1-Line Summary:**"):
                    errors.append(
                        f"{rel}:{idx + 2} missing immediate '> **1-Line Summary:**' after header"
                    )

    scan_targets = list(doc_files)
    if (root / "AGENTS.md").is_file():
        scan_targets.append(root / "AGENTS.md")

    file_cache = {}

    def check_anchor(src_rel: str, line_no: int, target_rel: str, symbol_expr: str):
        norm = target_rel.strip().replace("\\", "/")
        if norm.startswith(placeholder_prefixes) or any(ch in norm for ch in "<>[]*%$"):
            return
        target_path = root / norm
        if not target_path.is_file():
            errors.append(f"{src_rel}:{line_no} anchor file not found: {norm}")
            return
        if norm not in file_cache:
            file_cache[norm] = target_path.read_text(encoding="utf-8", errors="replace")
        body = file_cache[norm]
        for part in [p for p in re.split(r"(?:\.|::)+", symbol_expr.strip()) if p]:
            if part not in body:
                errors.append(
                    f"{src_rel}:{line_no} anchor symbol '{part}' (from '{symbol_expr}') not found in {norm}"
                )

    for md_path in scan_targets:
        rel = md_path.as_posix()
        for idx, line, _ in iter_non_fenced_lines(md_path):
            if docs_dir.is_dir() and not line.startswith("### ["):
                for rm in ref_re.finditer(line):
                    slug = rm.group(2)
                    tag_id = f"{rm.group(1)}: {slug}"
                    if (
                        slug == "Slug"
                        or "<" in slug
                        or (slug.startswith("Descriptive-") and tag_id not in defined_ids)
                    ):
                        continue
                    if tag_id not in defined_ids:
                        errors.append(
                            f"{rel}:{idx + 1} broken cross-link [{tag_id}] (not defined in docs/)"
                        )

            if re.match(r"^\s*[-*]\s+\*\*Verified By:\*\*\s*(.*)$", line):
                val = re.sub(r"^\s*[-*]\s+\*\*Verified By:\*\*\s*", "", line).strip()
                if not val:
                    errors.append(f"{rel}:{idx + 1} empty 'Verified By:' field")

            for cm in colon_anchor_re.finditer(line):
                f_path = cm.group(1) or cm.group(3)
                sym = cm.group(2) or cm.group(4)
                check_anchor(rel, idx + 1, f_path, sym)

            lm = legacy_bullet_re.match(line)
            if lm:
                f_path = lm.group(1)
                for sm in backtick_ident_re.finditer(lm.group(2)):
                    check_anchor(rel, idx + 1, f_path, sm.group(1))

    for w in warnings:
        print(w)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(
        f"Structure, UTF-8, cross-link ({len(defined_ids)} doc node(s)), and code/test anchor checks passed."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
