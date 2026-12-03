---
name: interactive-gate
description: >-
  Use on Path B tasks when requirements are ambiguous, 2+ architectural/UX directions exist, a
  choice is a one-way door, or the user asks to "run through the 6 Lens" / "/grill-me". Runs
  Look-Before-You-Ask, 6-lens constructive pushback, skill proposal checks, 1-to-1 D1/D2 tables
  paired with same-turn ask_question, and optional generative_ui previews. Do NOT use on clear
  Path A bug fixes or routine edits.
---

# Unified Interactive Gate (`interactive-gate` + `ask_question` + `/grill-me` + `generative_ui`)

Guides Path B planning, architectural decisions, and UI/UX choices in **simple, plain English** so misdirection, bloat, and false trade-offs are caught **before** writing code.

## 1. Pre-Build Thinking Frameworks & Constructive Pushback (Run Every Round)
- **Look Before You Ask:** Read referenced files, `docs/`, and connected code *before* your first Path B question—never ask the user what the repo or their context already answers.
- **Skill Proposal Check:** When 2+ skills overlap or a specialized skill applies to a Path B task, propose the candidate skill(s) for user confirmation alongside the decision round.
- **Active Pushback Rule:** Never rubber-stamp the user's first instinct. Test every proposal and newly unlocked branch against the 6 lenses below. Whenever a lens spots a flaw, unnecessary friction, false Either/Or, or higher-ROI alternative, **push back candidly in plain English** with the decision tag (e.g., `**[D2 · ROI / Friction Pushback]:** ...`) while always respecting the user's final choice.
- **6 Embedded Lenses:**
  1. **Intent vs. Execution:** State invariant *what & why* in 1 sentence; push back if a simpler mechanism achieves the exact same intent with fewer moving parts.
  2. **ROI & Friction Test:** Weigh user/agent value against ongoing upkeep, CI friction, complexity, context/token cost, and whether the agent/platform already handles it by default (`Keep / Simplify / Defer / Drop`) *before* building.
  3. **Mutually Exclusive vs. Inclusive Check:** Classify every decision explicitly, while **always setting `is_multi_select: true` on `ask_question`** so the user can pick an option AND type extra context/caveats in `'Other'` simultaneously:
     - **Mutually Exclusive (Either/Or):** Label the question `(Exclusive — pick 1 + optional Other notes)` and auto-hide Hybrid in the comparison table. If 2 exclusive options are ever checked together, reconcile as a hybrid if sensible or ask a 1-line tie-breaker.
     - **Mutually Inclusive / Composable:** Label the question `(Composable)` and surface a Hybrid/Combined path. Never present composable options as a false Either/Or.
  4. **Build vs. Reuse / Composable Hybrid:** Check existing OSS libraries, stdlib tools, `ecosystem-registry.json`, and `%LOCALAPPDATA%\SharedLibraries` before writing custom code.
  5. **Pre-Mortem ("How does this break in 3 months?"):** Surface the top 2–3 realistic failure modes (Windows quirks, offline failure, weak-model usability, or conflicts with `docs/DECISIONS_AND_TRAPS.md`).
  6. **One-Way vs. Two-Way Door (Reversibility):** Spend grilling rounds on hard-to-undo choices (schemas, storage formats, repo splits, public APIs); pick safe defaults for easily reversible choices.

## 2. Clear Pairing (`Analysis + Table/Bullets + generative_ui <-> ask_question`)
When presenting decisions to the user, keep analysis and clickable choices aligned with zero guesswork:
1. **Scale Formatting to Decision Complexity:**
   - **Multi-Decision / Complex Forks (2+ decisions or 3+ options):** Use shared `D1`/`D2` headings (`### D1: <Short Title> (Exclusive)` or `(Composable)`) and a compact Markdown comparison table (`Option | Pros | Cons | Hybrid / Notes`, omitting `Hybrid / Notes` on strictly Exclusive choices).
   - **Simple 1-Question Forks:** Concise bulleted trade-offs paired directly with `ask_question` are sufficient—no need for heavy table ceremony.
2. **Matching Option Labels + Inline Hints:**
   - Use the **same Option Label** in your analysis and in `ask_question`, prefixing the top pick with `(Recommended) ` and adding a concise 1-line hint (`— what this does in practice`).
3. **Mandatory Same-Turn `ask_question` Rule (Always `is_multi_select: true`):**
   - Whenever `ask_question` is available in your toolset, **NEVER end a Path B / grilling round with text-only options**. Emit the pushback + analysis (and `generative_ui` widget if visual) in visible text **AND invoke `ask_question` in the same turn**, always passing `is_multi_select: true` so `'Other'` stays active alongside single-choice selections.
   - Only load `references/nato-fallback.md` when `ask_question` is unavailable (text-only harnesses).

## 3. Iterative `/grill-me` Loop & `generative_ui` Integration
- **Visual / UI Decisions (`generative_ui` & `archify`):** Load `references/generative-ui.md` (and Antigravity's built-in `generative_ui` skill if needed) whenever a decision involves UI layout, theme, hierarchy, or interactive flow. Label visual option cards with the exact same `D1` / `Option Label` names used in the table and `ask_question` below it. For system architecture, workflow, sequence, dataflow, lifecycle, ERD, or one-page explainer visuals, invoke `archify` (checking for any existing `docs/diagrams/*-architecture.json` baseline first and saving rendered `.html` to `%USERPROFILE%\Downloads\`).
- **Dynamic Follow-Up Rounds (Round 2, 3, ...):** After `ask_question` returns the user's picks (including custom `"Other"` text):
  1. Check if those choices **unlocked new downstream decisions, conflicts, or visual/UX trade-offs**.
  2. If yes, open the next round with a 1-line state tracker (`Locked: D1=..., D2=... | Newly Unlocked: D3, ...`), run a fresh **6-lens pushback + `D3/D4` Markdown tables** (plus an updated `generative_ui` preview if UI changed), and immediately call `ask_question` again.
  3. **Convergence:** Stop automatically once no meaningful ambiguities remain (and offer a *"Proceed with recommended defaults for remaining minor details"* option once core architecture is settled).
- **Concrete Plan Handoff:** Summarize the locked decisions, record durable choices/traps in `docs/DECISIONS_AND_TRAPS.md` -> `docs/ARCHITECTURE.md`, and present/execute the concrete implementation plan.
