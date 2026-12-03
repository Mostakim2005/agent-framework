---
name: interactive-gate
description: >-
  Unified Path B interactive decision gate combining the 6 pre-build thinking frameworks,
  constructive pushback, native ask_question, iterative /grill-me follow-up loops, and
  generative_ui live previews. Enforces 1-to-1 matching (D1/D2 tags, verbatim option names,
  and inline hints) between 6-lens analysis, Markdown comparison tables, generative_ui previews,
  and ask_question choices so the user never has to guess which option maps to which analysis.
  Automatically falls back to references/nato-fallback.md only when ask_question is unavailable.
---

# Unified Interactive Gate (`interactive-gate` + `ask_question` + `/grill-me` + `generative_ui`)

Guides Path B planning, architectural decisions, and UI/UX choices in **simple, plain English** so misdirection, bloat, and false trade-offs are caught **before** writing code.

## 1. Pre-Build Thinking Frameworks & Constructive Pushback (Run Every Round)
- **Active Pushback Rule:** Never rubber-stamp the user's first instinct. Test every proposal and newly unlocked branch against the 6 lenses below. Whenever a lens spots a flaw, unnecessary friction, false Either/Or, or higher-ROI alternative, **push back candidly in plain English** with the decision tag (e.g., `**[D2 · ROI / Friction Pushback]:** ...`) while always respecting the user's final choice.
- **6 Embedded Lenses:**
  1. **Intent vs. Execution:** State invariant *what & why* in 1 sentence; push back if a simpler mechanism achieves the exact same intent with fewer moving parts.
  2. **ROI & Friction Test:** Weigh user/agent value against ongoing upkeep, CI friction, complexity, and context/token cost (`Keep / Simplify / Defer / Drop`) *before* building.
  3. **Mutually Exclusive vs. Inclusive Check:** Classify every decision explicitly:
     - **Mutually Exclusive (Either/Or):** Choosing one rules out the others -> `is_multi_select: false`, auto-hide Hybrid.
     - **Mutually Inclusive / Composable:** Options can coexist, layer, or be cherry-picked -> `is_multi_select: true`, surface a Hybrid/Combined path. Never present composable options as a false Either/Or.
  4. **Build vs. Reuse / Composable Hybrid:** Check existing OSS libraries, stdlib tools, `ecosystem-registry.json`, and `%LOCALAPPDATA%\SharedLibraries` before writing custom code.
  5. **Pre-Mortem ("How does this break in 3 months?"):** Surface the top 2–3 realistic failure modes (Windows quirks, offline failure, weak-model usability, or conflicts with `docs/DECISIONS_AND_TRAPS.md`).
  6. **One-Way vs. Two-Way Door (Reversibility):** Spend grilling rounds on hard-to-undo choices (schemas, storage formats, repo splits, public APIs); pick safe defaults for easily reversible choices.

## 2. Zero-Guesswork 1-to-1 Pairing (`Analysis + Table + generative_ui <-> ask_question`)
When presenting decisions to the user, keep every artifact visibly locked together so they can read the analysis and click the exact matching choice with zero guesswork:
1. **Shared Decision IDs (`D1`, `D2`, `D3`, ...):**
   - Header every Markdown section as `### D1: <Short Decision Title> (Mutually Inclusive / Composable)` or `### D2: <Short Decision Title> (Mutually Exclusive — Either/Or)`.
   - Start the corresponding `ask_question` prompt with the **exact same ID and title**: `"D1: <Short Decision Title> — <clear question>"`.
2. **Verbatim Option Labels + Inline Hints:**
   - Every row in the Markdown comparison table (`Option | Exclusive/Inclusive | Pros | Cons | Hybrid / Notes`, omitting `Hybrid / Notes` on strictly Exclusive choices) uses a short, distinct **Option Label**.
   - Every option string inside `ask_question` MUST start with `(Recommended) ` (for the top pick) + the **exact same Option Label** from the table + a **concise 1-line hint** (`— what this does in practice`):
     - Table `Option`: `Targeted Core Sync` *(Recommended)*
     - `ask_question` option: `"(Recommended) Targeted Core Sync — syncs only AGENTS.md and core skills without touching custom MCPs"`
3. **Mandatory Same-Turn `ask_question` Rule:**
   - Whenever `ask_question` is available in your toolset, **NEVER end a Path B / grilling round with text-only Markdown tables**. Always emit the 6-lens pushback + Markdown tables (and `generative_ui` widget if visual) in visible text **AND invoke `ask_question` in the same turn**.
   - Remind the user in 1 line that they can also use **"Other"** in `ask_question` to combine picks or steer freely.
   - Only load `references/nato-fallback.md` when `ask_question` is unavailable (text-only harnesses).

## 3. Iterative `/grill-me` Loop & `generative_ui` Integration
- **Visual / UI Decisions (`generative_ui`):** Load `references/generative-ui.md` (and Antigravity's built-in `generative_ui` skill if needed) whenever a decision involves UI layout, theme, hierarchy, or interactive flow. Label visual option cards with the exact same `D1` / `Option Label` names used in the table and `ask_question` below it.
- **Dynamic Follow-Up Rounds (Round 2, 3, ...):** After `ask_question` returns the user's picks (including custom `"Other"` text):
  1. Check if those choices **unlocked new downstream decisions, conflicts, or visual/UX trade-offs**.
  2. If yes, open the next round with a 1-line state tracker (`Locked: D1=..., D2=... | Newly Unlocked: D3, ...`), run a fresh **6-lens pushback + `D3/D4` Markdown tables** (plus an updated `generative_ui` preview if UI changed), and immediately call `ask_question` again.
  3. **Convergence:** Stop automatically once no meaningful ambiguities remain (and offer a *"Proceed with recommended defaults for remaining minor details"* option once core architecture is settled).
- **Concrete Plan Handoff:** Summarize the locked decisions, record durable choices/traps in `docs/DECISIONS_AND_TRAPS.md` -> `docs/ARCHITECTURE.md`, and present/execute the concrete implementation plan.
