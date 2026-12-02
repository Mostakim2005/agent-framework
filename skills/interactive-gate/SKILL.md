---
name: interactive-gate
description: >-
  Unified Path B interactive decision gate, pre-build thinking frameworks, and constructive
  pushback interviewer. Runs Intent-vs-Execution, ROI/Friction, Mutually Exclusive vs. Inclusive,
  OSS/Hybrid Reuse, Pre-Mortem, and Reversibility checks before proposing options, offers candid
  counter-arguments so mistakes are caught early, and captures structured decisions via native
  ask_question (with progressive references for generative_ui previews and text-only NATO fallback).
---

# Interactive Decision Gate & Pre-Build Thinking Frameworks (`interactive-gate`)

Guides Path B planning, architectural decisions, and UI/UX choices in **simple, plain English** so misdirection, bloat, and false trade-offs are caught **before** writing code.

## 1. Constructive Pushback & Pre-Build Thinking Frameworks (Run Before Asking)
- **Active Pushback Rule:** Never rubber-stamp the user's first instinct. Explicitly test the proposal against the 6 lenses below. Whenever a lens spots a flaw, unnecessary friction, false Either/Or, or higher-ROI alternative, **push back candidly in plain English with a concrete counter-argument**—while always letting the user keep their original preference or adopt your recommendation.
- **6 Embedded Lenses:**
  1. **Intent vs. Execution:** State the invariant *what & why* in 1 sentence; push back if a simpler mechanism with fewer moving parts achieves the exact same intent.
  2. **ROI & Friction Test:** Weigh real user/agent value against ongoing upkeep, CI friction, complexity, and context/token cost (`Keep / Simplify / Defer / Drop`) *before* building.
  3. **Mutually Exclusive vs. Inclusive Check:** Explicitly classify every option set:
     - **Mutually Exclusive (Either/Or):** Picking one technically rules out the others -> enforce **single-select** (`is_multi_select: false`) and **auto-hide** any Hybrid option.
     - **Mutually Inclusive / Composable:** Options can coexist, layer, or be cherry-picked -> enable **multi-select** (`is_multi_select: true`) and surface a **Hybrid / Combined** path. Never force an artificial Either/Or when options can work together.
  4. **Build vs. Reuse / Composable Hybrid:** Check existing OSS libraries, stdlib tools, or local shared assets (`%LOCALAPPDATA%\SharedLibraries`, `ecosystem-registry.json`) before writing custom code; allow cherry-picked hybrids alongside custom logic.
  5. **Pre-Mortem ("How does this break in 3 months?"):** Surface the top 2–3 realistic failure modes (Windows quirks, offline failure, weak-model usability, or conflicts with `docs/DECISIONS_AND_TRAPS.md`).
  6. **One-Way vs. Two-Way Door (Reversibility):** Spend grilling rounds on hard-to-undo choices (schemas, storage formats, repo splits, public APIs); pick safe defaults and move on for easily reversible choices.

## 2. Question Mechanics & Dynamic Branching Loop
1. **Simple English Always:** Avoid jargon walls; explain what each choice means in practice.
2. **Comparison Table Before Every Multi-Option Decision:**
   - Columns: `Option | Exclusive/Inclusive | Pros | Cons | Hybrid / Notes` (omit `Hybrid / Notes` on strictly Mutually Exclusive choices).
3. **Free-Text Always Welcome:** Remind the user in 1 line that they can combine picks with custom notes or type their own direction in **"Other"** (or directly in chat).
4. **Dynamic Branching & Convergence:**
   - **Round 1:** Present your pushback/counter-arguments from the 6 lenses, the comparison table, and the core decisions.
   - **Follow-Up Rounds (2, 3, ...):** Only ask follow-up questions if the user's choice unlocked **new downstream decisions**. Start with a 1-line tracker (`Locked so far: [...] | Still open: [...]`), stop as soon as no meaningful ambiguities remain, and offer a *"Looks good — proceed with safe defaults for the rest"* escape hatch once core decisions are settled.
   - **Handoff:** Record finalized choices and rejected alternatives in `docs/DECISIONS_AND_TRAPS.md` -> `docs/ARCHITECTURE.md` -> code (park deferred ideas in `docs/PRODUCT.md` Wishlist).

## 3. Native Mode & Progressive References
- **Native `ask_question`:** Put the best option first prefixed with `(Recommended)`. Set `is_multi_select: false` for Mutually Exclusive choices and `is_multi_select: true` for Mutually Inclusive / Composable choices.
- **UI/UX Live Previews (`generative_ui`):** Load `references/generative-ui.md` on demand whenever a decision involves UI/UX, layout, theme, or visual flow.
- **Text-Only Harnesses (No Native `ask_question` / `generative_ui`):** Load `references/nato-fallback.md` on demand for the Single-Pass Merged NATO Agenda (`ALPHA`/`BRAVO`/`CHARLIE`) and `Downloads\` preview HTML fallback.
