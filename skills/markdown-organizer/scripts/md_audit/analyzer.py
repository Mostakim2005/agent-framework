from __future__ import annotations

from .parser import *

def analyze_markdown(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    fm_end, fm_keys, unclosed_fm = parse_frontmatter(lines)

    syntax_issues: list[dict[str, Any]] = []
    if unclosed_fm:
        syntax_issues.append(
            {"type": "unclosed_frontmatter", "line": 1, "detail": "YAML frontmatter '---' is not closed"}
        )

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_start_line = 0
    fence_lang = ""
    fence_lines: list[str] = []
    in_obs_comment = False
    obs_comment_start = 0

    non_fence_lines: list[tuple[int, str]] = []
    heading_occurrences: dict[str, list[int]] = defaultdict(list)
    line_occurrences: dict[str, list[int]] = defaultdict(list)
    ai_filler_hits: list[dict[str, Any]] = []
    version_markers: list[dict[str, Any]] = []
    plugin_blocks: list[dict[str, Any]] = []
    dataview_fields: set[str] = set()
    block_ids: list[str] = []
    callout_types: list[str] = []
    task_counts: Counter[str] = Counter()
    obs_comment_count = 0

    blank_run = 0
    table_expected_cols: int | None = None
    table_start_line = 0

    for idx, line in enumerate(lines):
        lineno = idx + 1
        if idx < fm_end:
            continue

        fm_match = FENCE_RE.match(line)
        if fm_match:
            marker = fm_match.group(2)
            rest = fm_match.group(3).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                fence_start_line = lineno
                fence_lang = rest.split()[0] if rest else ""
                fence_lines = []
                prev_idx = idx - 1
                while prev_idx >= fm_end and not lines[prev_idx].strip():
                    prev_idx -= 1
                if prev_idx >= fm_end:
                    prev_clean = lines[prev_idx].strip().lower().rstrip(":")
                    if prev_clean in STRAY_PASTE_LABELS and not fence_lang:
                        syntax_issues.append(
                            {
                                "type": "stray_paste_label",
                                "line": prev_idx + 1,
                                "detail": f"Stray label '{lines[prev_idx].strip()}' before unlabeled code fence at line {lineno}",
                            }
                        )
                table_expected_cols = None
                blank_run = 0
                continue
            elif marker[0] == fence_char and len(marker) >= fence_len and not rest:
                if is_plugin_lang(fence_lang):
                    digest = hashlib.sha256("\n".join(fence_lines).encode("utf-8")).hexdigest()[:12]
                    plugin_blocks.append(
                        {"lang": fence_lang.lower(), "line": fence_start_line, "sha256_12": digest}
                    )
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_lang = ""
                fence_lines = []
                blank_run = 0
                continue

        if in_fence:
            fence_lines.append(line)
            continue

        # Handle multi-line Obsidian comments %% ... %%
        stripped = line.strip()
        if not in_obs_comment and stripped.startswith("%%") and stripped.count("%%") == 1:
            in_obs_comment = True
            obs_comment_start = lineno
            obs_comment_count += 1
            table_expected_cols = None
            continue
        if in_obs_comment:
            if "%%" in stripped:
                in_obs_comment = False
            continue

        # Inline %%...%% comments
        inline_comments = OBS_COMMENT_INLINE_RE.findall(line)
        if inline_comments:
            obs_comment_count += len(inline_comments)

        non_fence_lines.append((lineno, line))

        if not stripped:
            blank_run += 1
            if blank_run == 4:
                syntax_issues.append(
                    {"type": "excessive_blank_lines", "line": lineno, "detail": "4+ consecutive blank lines"}
                )
            table_expected_cols = None
            continue
        blank_run = 0

        # Track block IDs (^abc123)
        bm = BLOCK_ID_RE.search(line)
        if bm:
            block_ids.append(bm.group(1))

        # Track Callouts (> [!type])
        cm = CALLOUT_RE.match(line)
        if cm:
            callout_types.append(cm.group(1).lower())

        # Track Tasks (- [ ], - [x], etc.)
        tm = TASK_RE.match(line)
        if tm:
            task_counts[tm.group(1)] += 1

        # Track Dataview fields
        dvm = DATAVIEW_LINE_RE.match(line)
        if dvm and not TABLE_ROW_RE.match(line):
            dataview_fields.add(dvm.group(1).strip().lower())
        for dvi_k, _ in DATAVIEW_INLINE_RE.findall(line):
            dataview_fields.add(dvi_k.strip().lower())

        # Table consistency check
        if TABLE_ROW_RE.match(line):
            cells = re.split(r"(?<!\\)\|", stripped)[1:-1]
            col_count = len(cells)
            if table_expected_cols is None:
                table_expected_cols = col_count
                table_start_line = lineno
            elif col_count != table_expected_cols:
                syntax_issues.append(
                    {
                        "type": "ragged_table_row",
                        "line": lineno,
                        "detail": f"Table started at line {table_start_line} with {table_expected_cols} cols, row has {col_count}",
                    }
                )
            continue
        else:
            table_expected_cols = None

        # Headings
        hm = HEADING_RE.match(stripped)
        if hm:
            norm_h = normalize_heading(hm.group(2))
            heading_occurrences[norm_h].append(lineno)
            if VERSION_MARKER_RE.match(stripped):
                version_markers.append({"line": lineno, "text": stripped})
            continue

        # AI conversational filler check
        for pat in AI_FILLER_PATTERNS:
            if pat.search(stripped):
                ai_filler_hits.append({"line": lineno, "preview": stripped[:90]})
                break

        # Exact duplicate long prose/list lines
        if len(stripped) >= 45 and not TABLE_SEP_RE.match(stripped):
            line_occurrences[stripped].append(lineno)

    if in_fence:
        syntax_issues.append(
            {
                "type": "unclosed_code_fence",
                "line": fence_start_line,
                "detail": f"Code fence '{fence_char * fence_len}' opened at line {fence_start_line} ({fence_lang or 'no lang'}) is never closed",
            }
        )
    if in_obs_comment:
        syntax_issues.append(
            {
                "type": "unclosed_obsidian_comment",
                "line": obs_comment_start,
                "detail": f"Obsidian comment '%%' opened at line {obs_comment_start} is never closed",
            }
        )

    url_occurrences: dict[str, list[int]] = defaultdict(list)
    for lineno, line in non_fence_lines:
        for raw_u in URL_RE.findall(line):
            url_occurrences[strip_url_trailing(raw_u)].append(lineno)

    duplicate_urls = {u: lns for u, lns in url_occurrences.items() if len(lns) > 1}
    duplicate_headings = {h: lns for h, lns in heading_occurrences.items() if len(lns) > 1}
    duplicate_lines = {
        (ln[:80] + ("..." if len(ln) > 80 else "")): lns
        for ln, lns in line_occurrences.items()
        if len(lns) > 1
    }

    non_fence_text = "\n".join(l for _, l in non_fence_lines)
    wikilinks = sorted(set(WIKILINK_RE.findall(non_fence_text)))
    tags = sorted(set(INLINE_TAG_RE.findall(non_fence_text)))

    return {
        "syntax_issues": syntax_issues,
        "duplicates": {
            "repeated_headings": duplicate_headings,
            "repeated_urls": duplicate_urls,
            "repeated_lines": duplicate_lines,
            "version_markers": version_markers,
            "ai_filler_hits": ai_filler_hits,
        },
        "obsidian": {
            "frontmatter_keys": fm_keys,
            "wikilinks_and_embeds_count": len(wikilinks),
            "headings": sorted(heading_occurrences.keys()),
            "block_ids": sorted(set(block_ids)),
            "callouts": sorted(set(callout_types)),
            "callout_count": len(callout_types),
            "dataview_fields": sorted(dataview_fields),
            "plugin_blocks": plugin_blocks,
            "task_counts": dict(task_counts),
            "comment_blocks_count": obs_comment_count,
            "inline_tags_count": len(tags),
        },
    }


def extract_preservation_sets(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    fm_end, fm_keys, _ = parse_frontmatter(lines)

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_lang = ""
    fence_lines: list[str] = []
    non_fence_lines: list[str] = []

    plugin_blocks: list[tuple[str, str]] = []
    callout_headers: Counter[str] = Counter()
    task_counts: Counter[str] = Counter()
    dataview_fields: set[str] = set()
    block_ids: set[str] = set()
    headings_norm: set[str] = set()

    for idx, line in enumerate(lines):
        if idx < fm_end:
            continue
        fm_match = FENCE_RE.match(line)
        if fm_match:
            marker = fm_match.group(2)
            rest = fm_match.group(3).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                fence_lang = rest.split()[0].lower() if rest else ""
                fence_lines = []
                continue
            elif marker[0] == fence_char and len(marker) >= fence_len and not rest:
                if is_plugin_lang(fence_lang):
                    digest = hashlib.sha256("\n".join(fence_lines).encode("utf-8")).hexdigest()[:12]
                    plugin_blocks.append((fence_lang, digest))
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_lang = ""
                fence_lines = []
                continue
        if in_fence:
            fence_lines.append(line)
            continue

        non_fence_lines.append(line)
        hm = HEADING_RE.match(line.strip())
        if hm:
            headings_norm.add(normalize_heading(hm.group(2)))
        bm = BLOCK_ID_RE.search(line)
        if bm:
            block_ids.add(bm.group(1))
        cm = CALLOUT_RE.match(line)
        if cm:
            callout_headers[cm.group(1).lower()] += 1
        tm = TASK_RE.match(line)
        if tm:
            task_counts[tm.group(1)] += 1
        dvm = DATAVIEW_LINE_RE.match(line)
        if dvm and not TABLE_ROW_RE.match(line):
            dataview_fields.add(dvm.group(1).strip().lower())
        for dvi_k, _ in DATAVIEW_INLINE_RE.findall(line):
            dataview_fields.add(dvi_k.strip().lower())

    body = "\n".join(non_fence_lines)
    urls = sorted({strip_url_trailing(u) for u in URL_RE.findall(text)})
    prices = sorted(set(PRICE_RE.findall(body)))
    wikilinks = sorted(set(WIKILINK_RE.findall(body)))

    code_ids: set[str] = set()
    for span in INLINE_CODE_RE.findall(body):
        cleaned = span.strip()
        if len(cleaned) >= 3 and any(c.isalnum() for c in cleaned) and not cleaned.startswith("http"):
            code_ids.add(cleaned)

    catalog_entities: set[str] = set()
    inline_bold: set[str] = set()
    for line in non_fence_lines:
        is_entry = bool(BOLD_ENTRY_LINE_RE.match(line) or TABLE_ROW_RE.match(line))
        for ent in BOLD_ENTITY_RE.findall(line):
            cleaned = re.sub(r"\s+", " ", ent.strip(" :—–-.,"))
            if len(cleaned) >= 4 and any(c.isalpha() for c in cleaned):
                if cleaned.lower() in {"best for", "option", "pros", "cons", "title", "platform", "notes"}:
                    continue
                if is_entry:
                    catalog_entities.add(cleaned)
                else:
                    inline_bold.add(cleaned)

    comments = sorted(
        {
            c.strip()
            for c in re.findall(r"%%([\s\S]*?)%%", body)
            if len(c.strip()) >= 4
        }
    )

    return {
        "frontmatter_keys": fm_keys,
        "urls": urls,
        "prices": prices,
        "wikilinks": wikilinks,
        "code_ids": sorted(code_ids),
        "catalog_entities": sorted(catalog_entities),
        "inline_bold": sorted(inline_bold),
        "block_ids": sorted(block_ids),
        "headings_norm": sorted(headings_norm),
        "callout_headers": dict(callout_headers),
        "task_counts": dict(task_counts),
        "dataview_fields": sorted(dataview_fields),
        "plugin_blocks": sorted(plugin_blocks),
        "comments": comments,
    }


def scan_incoming_backlinks(vault_root: pathlib.Path, target_note: pathlib.Path) -> dict[str, Any]:
    """Scan vault .md files for links targeting target_note, including #Heading and ^block-id anchors."""
    stem_lower = target_note.stem.lower()
    try:
        rel_no_ext = target_note.resolve().relative_to(vault_root.resolve()).with_suffix("").as_posix().lower()
    except ValueError:
        rel_no_ext = stem_lower

    referencing_files: set[str] = set()
    referenced_headings: set[str] = set()
    referenced_block_ids: set[str] = set()
    total_links = 0

    for root, dirs, files in os.walk(vault_root):
        dirs[:] = [d for d in dirs if d not in DEFAULT_VAULT_EXCLUDES]
        for fname in files:
            if not fname.endswith(".md"):
                continue
            fpath = pathlib.Path(root) / fname
            if fpath.resolve() == target_note.resolve():
                continue
            try:
                content, _ = read_utf8_no_bom(fpath)
            except Exception:
                continue
            for raw_link in WIKILINK_RE.findall(content):
                target_part = raw_link.split("|", 1)[0].strip()
                if not target_part:
                    continue
                if "#" in target_part:
                    note_part, anchor = target_part.split("#", 1)
                else:
                    note_part, anchor = target_part, ""
                note_norm = note_part.strip().replace("\\", "/").lower()
                if note_norm.endswith(".md"):
                    note_norm = note_norm[:-3]
                if note_norm in {stem_lower, rel_no_ext}:
                    total_links += 1
                    referencing_files.add(str(fpath.relative_to(vault_root)))
                    anchor = anchor.strip()
                    if anchor.startswith("^"):
                        referenced_block_ids.add(anchor)
                    elif anchor:
                        referenced_headings.add(normalize_heading(anchor))

    return {
        "vault_root": str(vault_root),
        "total_incoming_links": total_links,
        "referencing_files": sorted(referencing_files),
        "referenced_headings": sorted(referenced_headings),
        "referenced_block_ids": sorted(referenced_block_ids),
    }


def resolve_backup_path(target: pathlib.Path, backup_dir: pathlib.Path | None) -> pathlib.Path:
    if backup_dir is None:
        return pathlib.Path(str(target) + ".bak")
    backup_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(str(target.resolve()).encode("utf-8")).hexdigest()[:8]
    return backup_dir / f"{target.name}.{digest}.bak"


