---
name: interactive-gate
description: >-
  Fallback multi-choice confirmation gate, multi-round edge-case clearing, and visual preview
  protocol for agent harnesses that lack native interactive questioning or inline HTML/UI tools
  (e.g., DeepSeek Harness, CommandCode, Freebuff, or plain CLI sessions). Provides the simplified
  single-pass NATO merged agenda (ALPHA/BRAVO/CHARLIE with continuous numbering) and standalone
  preview/*.html fallback. Skip when the harness has native interactive tools (e.g., Antigravity
  ask_question, /grill-me, generative_ui).
---

# Interactive Confirmation Gate & Visual Preview Fallback (`interactive-gate`)

Use this skill **only** when the active agent harness lacks native interactive multi-choice questioning (e.g., `ask_question`, `/grill-me`) or inline interactive UI rendering (e.g., `generative_ui`). When native interactive tools are available, use them instead.

## 1. Single-Pass Merged NATO Agenda (Text-Only Confirmation Gate)

Do **not** write a separate summary/report above a second "Questions" section. Group everything into **one single merged agenda** by topic so the user reads and decides once from top to bottom:

- **Voice-Safe NATO Labels:** `ALPHA`, `BRAVO`, `CHARLIE`, `DELTA`, `ECHO`, `FOXTROT` (always `BRAVO`, never `Beta`).
- **Continuous Numbering Inside Each Topic:** `Bravo 1`, `Bravo 2`, `Bravo 3`, `Bravo 4` (never restart numbering inside the same topic).
- **Explicit Question Types:**
  - `[Pick One]` — single mutually exclusive choice
  - `[Multiple]` — multi-select (any combination, e.g., cherry-picked parts or optional extras)
  - `[Yes / No]` — binary do/don't
  - `[Confirm]` — straightforward topic with no open choices
- **Multi-Round Edge-Case Clearing:** If answers reveal new edge cases or architectural conflicts, run one tight follow-up NATO round covering only the newly uncovered decisions before writing code.

```markdown
**ALPHA — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English intent, findings, or proposed changes.]
* **`[Yes / No]` — Alpha:** [Clear do/don't question in simple English?]

**BRAVO — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English intent, findings, or proposed changes.]
* **`[Pick One]` — [Single-choice question?]**
  * **Bravo 1 *(recommended)*:** [Option] — [What this means in practice.]
  * **Bravo 2:** [Option] — [What this means in practice.]
* **`[Multiple]` — [Cherry-pickable parts or optional extras?]**
  * **Bravo 3:** [Option] — [Simple explanation.]
  * **Bravo 4:** [Option] — [Simple explanation.]

**CHARLIE — [Short Topic Name]**
* **Findings & Plan:** [Straightforward item with no open choices.]
* **`[Confirm]` — Charlie:** [Short reconfirmation prompt?]
```

## 2. Fallback Visual Previews (Strictly When Requested)

When the harness cannot render inline interactive widgets (`generative_ui`) and the user explicitly asks for a visual preview:
- **UI/UX or Visual Changes:** Create a self-contained HTML/CSS/JS preview inside root `preview/` beside `docs/` (never inside `docs/`), using kebab-case (e.g., `preview/theme-toggle.html`).
- **Logic / Flow Changes:** Render an Obsidian- & GitHub-compatible Mermaid flowchart with `classDef` colors, a **Legend** subgraph, and labeled directional arrows.
- **File / System Operations:** Present a Before -> After table (`Target | Action | Outcome`).
