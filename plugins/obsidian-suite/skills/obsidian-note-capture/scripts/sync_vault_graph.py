#!/usr/bin/env python3
"""Auto-sync Go Down lists from multi-parent Go Up links, rebuild Vault Map, and report hygiene."""

import argparse
import os
import re
import subprocess
import sys
from collections import defaultdict

SKIP_DIRS = {
    ".obsidian",
    ".trash",
    ".git",
    ".agents",
    ".freebuff",
    ".opencode",
    "Excalidraw",
    "Archive",
    "Backups",
    "Templates",
    "Inbox",
    "Life OS",
    "attach",
    "Attachments",
    "Recordings",
}


def extract_list_field(fm: str, key: str) -> list[str]:
    vals = []
    in_key = False
    pat = re.compile(rf"^{re.escape(key)}:\s*(.*)$")
    for line in fm.splitlines():
        m = pat.match(line)
        if m:
            rest = m.group(1).strip()
            if rest:
                vals.extend(re.findall(r"\[\[([^\]|#]+)", rest))
                in_key = False
            else:
                in_key = True
            continue
        if in_key:
            if line.startswith("  - ") or line.startswith("- "):
                vals.extend(re.findall(r"\[\[([^\]|#]+)", line))
            elif re.match(r"^[A-Za-z]", line):
                break
    return [v.strip() for v in vals if v.strip()]


def replace_go_down(fm: str, children: list[str]) -> str | None:
    """Replace only the Go Down block in frontmatter, preserving all other keys & order."""
    lines = fm.splitlines()
    out = []
    i = 0
    found = False
    while i < len(lines):
        if re.match(r"^Go Down:\s*.*$", lines[i]):
            found = True
            out.append("Go Down:")
            for c in children:
                out.append(f'  - "[[{c}]]"')
            i += 1
            while i < len(lines) and (lines[i].startswith("  - ") or lines[i].startswith("- ")):
                i += 1
            continue
        out.append(lines[i])
        i += 1
    if not found:
        return None
    new_fm = "\n".join(out)
    return new_fm if new_fm != fm else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--vault",
        default=r"C:\Users\kazir\Documents\Obsidian Vaults\Zettelkasten",
    )
    parser.add_argument("--apply", action="store_true", help="Write updated Go Down blocks")
    parser.add_argument("--rebuild-map", action="store_true", help="Regenerate System/Vault Map.md")
    args = parser.parse_args()

    vault = args.vault
    all_targets = set()
    for root, dirs, files in os.walk(vault):
        if ".obsidian" in root or ".trash" in root:
            continue
        for f in files:
            all_targets.add(f.lower())
            all_targets.add(os.path.splitext(f)[0].lower())

    stem_to_path = {}
    children_by_parent = defaultdict(set)
    missing_fm = []
    broken_links = []
    studies_mocs = []

    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in sorted(dirs) if d not in SKIP_DIRS]
        for f in sorted(files):
            if not f.endswith(".md") or f in ("AGENTS.md", "Vault Map.md"):
                continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, vault)
            stem = os.path.splitext(f)[0]
            stem_to_path[stem.lower()] = (stem, full, rel)

            txt = open(full, encoding="utf-8", errors="ignore").read()
            m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", txt, re.S)
            if not m:
                missing_fm.append(rel)
                continue
            fm, _ = m.group(1), m.group(2)

            for parent in extract_list_field(fm, "Go Up"):
                if parent.lower() != stem.lower():
                    children_by_parent[parent.lower()].add(stem)

            for link in re.findall(r"\[\[([^\]|#]+)", txt):
                tgt = link.strip()
                if tgt and tgt.lower() not in all_targets:
                    broken_links.append((rel, tgt))

            if rel.startswith("Studies" + os.sep) and ("(MOC)" in stem or "Map of Content" in rel):
                studies_mocs.append(rel)

    # Compute Go Down updates
    updates = []
    for parent_key, child_set in sorted(children_by_parent.items()):
        if parent_key not in stem_to_path:
            continue
        _, full, rel = stem_to_path[parent_key]
        txt = open(full, encoding="utf-8", errors="ignore").read()
        m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", txt, re.S)
        if not m:
            continue
        fm, body = m.group(1), m.group(2)
        sorted_children = sorted(child_set, key=lambda s: s.lower())
        new_fm = replace_go_down(fm, sorted_children)
        if new_fm is not None:
            updates.append((full, rel, len(sorted_children), f"---\n{new_fm}\n---\n{body}"))

    print(f"Go Down sync candidates: {len(updates)} hub/parent note(s)")
    for _, rel, cnt, _ in updates[:15]:
        print(f"  SYNC: {rel} ({cnt} children)")
    if len(updates) > 15:
        print(f"  ... (+{len(updates) - 15} more)")

    if args.apply:
        for full, _, _, new_txt in updates:
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(new_txt)
        print(f"APPLIED: Updated Go Down on {len(updates)} note(s).")
    else:
        print("DRY-RUN: No files modified. Re-run with --apply to write.")

    if args.rebuild_map:
        map_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_vault_map.py")
        subprocess.run([sys.executable, map_script, "--vault", vault], check=True)

    print(f"\n=== HYGIENE REPORT ===")
    print(f"Missing frontmatter ({len(missing_fm)}):")
    for r in missing_fm:
        print(f"  - {r}")
    print(f"\nUnresolved [[wikilinks]] ({len(broken_links)}):")
    for src, tgt in broken_links:
        print(f"  - {src} -> [[{tgt}]]")

    # Detect potential duplicate Studies MOCs sharing first word
    by_prefix = defaultdict(list)
    for rel in studies_mocs:
        stem = os.path.splitext(os.path.basename(rel))[0]
        first = stem.split()[0].lower()
        by_prefix[first].append(rel)
    dup_groups = {k: v for k, v in by_prefix.items() if len(v) > 1}
    print(f"\nPotential duplicate Studies MOC groups ({len(dup_groups)}):")
    for k, v in sorted(dup_groups.items()):
        print(f"  [{k}]: {', '.join(os.path.basename(x) for x in v)}")


if __name__ == "__main__":
    main()
