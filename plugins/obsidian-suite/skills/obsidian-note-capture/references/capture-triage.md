# Capture Triage Recipes & Templates (`obsidian-note-capture`)

## 1. Triage Card Template (Single Capture)

Present this compact card before writing:

```markdown
### Triage Card
- **Signal:** Keep in `Zettelkasten` | `RAG Manager` only | Discard
- **Action:** Create Standalone `Folder/Note Title.md` | Fold into `[[Existing Note]]`
- **Type:** `Academic` | `Non-Academic` | `Resource` | `Smart-Project` | `Area-Ongoing`
- **Go Up:** `[[Parent Hub or MOC]]`
- **Related:** `[[Cousin 1]]`, `[[Cousin 2]]`, `[[Cousin 3]]`
- **Tags:** `tag-one`, `tag-two`
- **Summary Preview:**
  - Bullet 1
  - Bullet 2
```

## 2. Batch Triage Table (Google Keep / Multi-Clip Exports)

For 2+ captures, show one merged table for single-pass approval:

| # | Capture Title / Snippet | Decision | Action (`Standalone` / `Fold`) | Folder | `Type` | `Go Up` | `tags` |
|---|---|---|---|---|---|---|---|
| 1 | ... | Keep | Fold → `[[Note]]` | `Studies/...` | `Academic` | `[[MOC]]` | `tag-1` |
| 2 | ... | Discard | — | — | — | — | — |

## 3. Canonical Standalone Note Template

```markdown
---
aliases:
  - "Alternative Name or Question Form"
tags:
  - "kebab-tag-1"
  - "kebab-tag-2"
Go Up:
  - "[[Single Parent]]"
Go Down:
Related:
  - "[[Cousin 1]]"
  - "[[Cousin 2]]"
Type: Non-Academic
Mastery: Learning
Last Retrieved:
---

# Topic Title

> [!abstract] Summary
> - Core takeaway or claim in 1 sentence.
> - Key nuance, caveat, or why it matters.

> [!quote] Source / Claim — @author (Platform, YYYY-MM-DD)
> Original wording / structured key points preserved losslessly.
> Source: https://example.com/...

## Key Points & Synthesis
- Cleaned, organized breakdown (preserving original intent).
```

## 4. Source-Specific Cleanup Recipes

- **Google Keep:** Often mixes quick todos, links, half-thoughts, and useful snippets. Split multi-topic Keep notes only if each part belongs to a different domain; discard stale reminders/shopping lists; batch-triage via the table above.
- **X / Twitter Threads:** Stitch numbered tweets into coherent paragraphs/bullets, strip engagement bait ("🧵 1/12", "RT if you agree"), keep exact statistics/quotes/links inside `> [!quote]`, and attribute `@handle` + date.
- **Reddit Posts & Comments:** Separate the OP's question/claim from high-signal replies; strip usernames/awards fluff unless the commenter's domain credential matters; preserve disagreements as distinct bullets.
- **Facebook Posts:** Strip UI chrome ("See more", reaction counts, share prompts), keep Bengali + English aliases when bilingual, and preserve claims as noun-phrase titles per `Zettelkasten/AGENTS.md` §9.
- **YouTube Transcripts:** Remove filler words ("um", "you know"), sponsor reads, and raw auto-caption line breaks; group into topic headings with key timestamps (`[12:34]`) for important explanations; keep raw full transcripts in `RAG Manager` if >2,000 words and store the distilled synthesis + timestamps in `Zettelkasten`.
