---
name: interactive-gate
description: >-
  Unified adaptive interactive decision gate, multi-round edge-case interviewer, and live visual
  preview skill. In harnesses with native interactive tools (e.g., Antigravity ask_question,
  /grill-me, generative_ui), pairs plain-English Pros/Cons/Hybrid Markdown comparison tables with
  inline HTML/Tailwind/JS visual previews and structured single-select (Either/Or) or multi-select
  (Composable) questions with free-text feedback across multiple rounds. Automatically falls back
  to the single-pass NATO merged agenda (ALPHA/BRAVO/CHARLIE) and Downloads\ preview HTML in
  text-only harnesses (DeepSeek Harness, CommandCode, Freebuff).
---

# Unified Adaptive Interactive Gate & Visual Preview Skill (`interactive-gate`)

Guides Path B planning, architectural decisions (`PRODUCT.md` → `DECISIONS_AND_TRAPS.md` → `ARCHITECTURE.md`), and UI/UX choices in **simple, plain English** across multiple rounds until every meaningful edge case is resolved.

## Core Decision Rules (Apply in Both Native & Fallback Modes)

1. **Simple English Always:** Avoid jargon walls. Explain what each choice means in practice for the user.
2. **Comparison Table Before Every Multi-Option Decision:** Present a concise Markdown table before asking:
   - Columns: `Option | Pros | Cons | Hybrid / Notes` (omit the `Hybrid / Notes` column or hide the Hybrid row whenever options are **strictly mutually exclusive**).
   - **Either/Or (Mutually Exclusive):** Explicitly state when choosing one option invalidates the others, enforce **single-select**, and **auto-hide any Hybrid option** when mixing is technically incompatible.
   - **Composable / Multi-Select:** When parts from multiple options can be combined (e.g., Fork A + Fork B + targeted custom code), explicitly enable **multi-select** and surface a **Hybrid / Cherry-Pick** path.
3. **Free-Text Always Welcome:** Always allow (and briefly remind the user in 1 line) that they can combine selected options with custom text feedback — or skip selecting any option and type their own direction in **"Other"** (native) or directly in chat.
4. **Ongoing Dynamic Branching Loop (`/grill-me` State Machine):**
   - **Round 1 (Core Intent, Execution Method & Reuse):** Challenge the execution method against `docs/PRODUCT.md` intent and evaluate composable OSS/software reuse or hybrid combinations.
   - **Dynamic Follow-Up Rounds (2, 3, ...):** After every user reply (including custom free-text notes), check whether the chosen path **unlocked new downstream decisions** (e.g., picking a hybrid fork mix raises a license-isolation or API-bridge question, or a UI choice raises an edge-case state question). If yes, immediately run a focused follow-up round covering **only** those newly unlocked branches — updating the `generative_ui` preview whenever UI choices evolve.
   - **Convergence & Anti-Fatigue Guard:** Start every follow-up round with a 1-line tracker (`Locked so far: [...] | Still open: [...]`). Stop automatically the instant no meaningful ambiguities remain, and offer a **"Looks good — proceed with safe defaults for the rest"** escape hatch once core decisions are settled. Never ask trivial yes/no questions that safe engineering defaults already answer.
   - **Handoff:** Once converged, record the finalized choices and rejected paths in `docs/DECISIONS_AND_TRAPS.md` → `docs/ARCHITECTURE.md` → code.

---

## Mode A: Native Interactive Harnesses (Antigravity & Equivalent)

Use this mode whenever the harness provides native interactive questioning (`ask_question`) and/or inline HTML rendering (`generative_ui`).

### 1. Live Visual Previews (`generative_ui` + Offline `SharedLibraries`) — Automatic for UI/UX Choices
Whenever a decision involves **UI/UX, layout, theme, visual hierarchy, or interactive flow**, render a compact live preview **above** the `ask_question` prompt so the user sees and interacts with the options before deciding:
- **Inline Widget (`<= 450px` tall):** Write a self-contained HTML artifact (`UserFacing: true`, `RequestFeedback: false`) using Antigravity's allowlisted Tailwind script (`https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js`), flush transparent body (`bg-transparent text-[var(--foreground)] p-0 m-0`), and semantic Light/Dark tokens (`--card`, `--card-border`, `--foreground`, `--muted-foreground`, `--primary`), then embed via `<agent-embed src="file:///<artifact_path>/widget.html"></agent-embed>`.
- **Standalone Artifact (`> 450px` tall):** Omit `<agent-embed>` and link the side-pane artifact when full-page space is needed.
- **Offline Library Inlining (Bypass CDN CSP Blocks):** `generative_ui` blocks external CDNs and `file://` `<script src>` tags. Whenever a preview benefits from reactivity, charts, SVG graphs, or Markdown rendering, **inline** the minified bundle directly from `%LOCALAPPDATA%\SharedLibraries` (`libraries.json`) inside `<script>...</script>`:
  - *Small / inline-ready:* `alpinejs\alpine.min.js` (~44 KB), `marked\marked.min.js` (~39 KB), `vue\vue.global.prod.js` (~154 KB), `chartjs`, `lucide\lucide.min.js`, `d3\d3.min.js` (~273 KB).
  - *Heavy / standalone-preferred:* `threejs\three.module.min.js` (~675 KB) or `mermaid` — save as a standalone preview in `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` rather than bloating an inline chat widget or polluting the repo.
- Remember: `generative_ui` is a sandboxed preview (it does not submit form state back to the agent) — always pair it with `ask_question` below to capture the user's structured decision.

### 2. Structured Questions (`ask_question`)
- **Either/Or:** Set `is_multi_select: false` (radio buttons — enforces picking one). Put the best default first with `(Recommended)`.
- **Composable / Multi-Select:** Set `is_multi_select: true` (checkboxes — pick any compatible mix).
- **Free-Text Input:** `ask_question` automatically adds an **"Other"** text box; add a brief 1-line note above the prompt reminding the user they can also type extra feedback in **"Other"** or reply in chat alongside/instead of selections.

---

## Mode B: Text-Only Harness Fallback (DeepSeek Harness, CommandCode, Freebuff)

When native `ask_question` or `generative_ui` tools are **unavailable**, automatically use the **Single-Pass Merged NATO Agenda**:

- Put each topic's concise **Findings & Plan** (including the Markdown Pros/Cons/Hybrid comparison table when relevant) directly inside its own NATO block — never split a separate report above a second questions block.
- **Voice-Safe NATO Labels:** `ALPHA`, `BRAVO`, `CHARLIE`, `DELTA`, `ECHO`, `FOXTROT` (always `BRAVO`, never `Beta`), with continuous numbering inside each topic (`Bravo 1`, `Bravo 2`, `Bravo 3`, `Bravo 4`).
- **Explicit Question Tags:**
  - `[Pick One]` — strictly Either/Or (choosing one invalidates the others; auto-hide Hybrid when incompatible)
  - `[Multiple]` — multi-select / cherry-pick any combination
  - `[Yes / No]` — binary do/don't
  - `[Confirm]` — straightforward topic with no open choices
- **Free-Text Reminder:** Include a 1-line footer: *"(You can reply with tags like `Alpha 1, Bravo 2 3`, add custom notes to any pick, or type your own direction instead.)"*
- **Visual Preview Fallback (Strictly When Requested):** Save a self-contained HTML/CSS/JS preview directly to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` (preserving exact upstream fork casing; never leave stale preview HTML inside the repo or `docs/`), Mermaid for logic flows, or a Before -> After table for file ops.

```markdown
**ALPHA — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English context + Markdown Pros/Cons table if comparing options.]
* **`[Pick One]` — [Either/Or question — choosing one rules out the other:]**
  * **Alpha 1 *(recommended)*:** [Option] — [What this means in practice.]
  * **Alpha 2:** [Option] — [What this means in practice.]

**BRAVO — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English context.]
* **`[Multiple]` — [Pick any compatible combination (or add custom text):]**
  * **Bravo 1 *(recommended)*:** [Option] — [Simple explanation.]
  * **Bravo 2:** [Option] — [Simple explanation.]
```
