#!/usr/bin/env python3
"""Generate a compact Tier-0 Vault Map (Domain Hubs -> MOCs) for progressive disclosure."""

import argparse
import os
import re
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
    "attach",
    "Attachments",
    "Recordings",
}


def parse_go_down(path: str) -> list[str]:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            head = "".join(fh.readline() for _ in range(60))
    except OSError:
        return []
    m = re.match(r"^---\r?\n(.*?)\r?\n---", head, re.S)
    if not m:
        return []
    fm = m.group(1)
    children = []
    in_go_down = False
    for line in fm.splitlines():
        if re.match(r"^Go Down:\s*$", line):
            in_go_down = True
            continue
        if in_go_down:
            if line.startswith("  - ") or line.startswith("- "):
                link = re.search(r"\[\[([^\]]+)\]\]", line)
                if link:
                    children.append(link.group(1))
            elif re.match(r"^[A-Za-z]", line):
                break
    return children


def build_map(vault_path: str) -> str:
    domain_counts = defaultdict(int)
    domain_mocs = defaultdict(list)
    total_notes = 0

    for root, dirs, files in os.walk(vault_path):
        dirs[:] = [d for d in sorted(dirs) if d not in SKIP_DIRS]
        rel_dir = os.path.relpath(root, vault_path)
        top = "(Root)" if rel_dir == "." else rel_dir.split(os.sep)[0]

        for f in sorted(files):
            if not f.endswith(".md"):
                continue
            if f in ("AGENTS.md", "Vault Map.md"):
                continue
            total_notes += 1
            domain_counts[top] += 1
            stem = os.path.splitext(f)[0]
            full = os.path.join(root, f)
            go_down = parse_go_down(full)
            is_moc = "(MOC)" in stem or "Map of Content" in rel_dir or stem == top or len(go_down) >= 3
            if is_moc and top != "(Root)":
                domain_mocs[top].append((stem, len(go_down)))

    lines = [
        "# Zettelkasten — Tier-0 Vault Map",
        "",
        f"> Auto-generated progressive-disclosure index ({total_notes} notes). Excluded from Knowledge Graph.",
        "> Read this map first (Tier 0), then use `rag_search` or `glob`/`grep` (Tier 1), then read lines 1–25 of top candidates (Tier 2).",
        "",
    ]

    for domain in sorted(d for d in domain_counts if d != "(Root)"):
        count = domain_counts[domain]
        mocs = domain_mocs.get(domain, [])
        lines.append(f"## {domain} ({count} notes)")
        if mocs:
            # Show hub first, then MOCs sorted alphabetically (cap at 15 per domain to keep compact)
            mocs_sorted = sorted(mocs, key=lambda x: (0 if x[0] == domain else 1, x[0].lower()))
            shown = mocs_sorted[:15]
            moc_strs = [f"`[[{name}]]` ({c})" if c else f"`[[{name}]]`" for name, c in shown]
            lines.append("- " + ", ".join(moc_strs))
            if len(mocs_sorted) > 15:
                lines.append(f"- *(+{len(mocs_sorted) - 15} more hubs/MOCs)*")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--vault",
        default=r"C:\Users\kazir\Documents\Obsidian Vaults\Zettelkasten",
        help="Path to Zettelkasten vault",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output path (defaults to <vault>/System/Vault Map.md)",
    )
    args = parser.parse_args()
    out_path = args.output or os.path.join(args.vault, "System", "Vault Map.md")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    content = build_map(args.vault)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(content)
    size_kb = os.path.getsize(out_path) / 1024
    print(f"Wrote {out_path} ({size_kb:.2f} KB)")


if __name__ == "__main__":
    main()
