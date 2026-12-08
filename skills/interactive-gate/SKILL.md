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

**Mandatory Decision Gate (Non-Negotiable):** Whenever **any decision** exists (2+ directions, ambiguity, scope choice, schema/API/storage fork, or confirmation gate), you **MUST** use `ask_question` (`is_multi_select: true`), `/grill-me` multi-round grilling, `generative_ui` visual previews, or the configured combination (`generative_ui` + `ask_question` + `/grill-me`). **NEVER** end a decision turn with text-only options or drafted `D1`/`D2` tables — verify that an `ask_question` tool call is actually emitted in the same turn before finishing.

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
1. **Scale Formatting & Drill to Concrete Choices:**
   - **Multi-Decision / Complex Forks (2+ decisions or 3+ options):** Use shared `D1`/`D2` headings (`### D1: <Short Title> (Exclusive)` or `(Composable)`) and a compact table (`Option | Pros | Cons | Hybrid / Notes`, omitting `Hybrid / Notes` on Exclusive). Probe concrete file/schema/boundary choices upfront rather than hiding them behind broad umbrella labels.
   - **Simple 1-Question Forks:** Concise bulleted trade-offs paired directly with `ask_question`.
   - **Matching Labels:** Use identical Option Labels in prose, `generative_ui`, and `ask_question` (prefix top pick with `(Recommended) ` + 1-line `— what this does` hint).
*   Load `references/generative-ui.md` (plus `generative_ui`) when a Path B decision involves **UI/UX/layout** OR **multi-repo/architecture matrices** (comparing 3+ repos, schemas, or module layouts). Render a compact interactive preview **above** `ask_question` using identical `D1`/`D2` IDs and Option Labels.
*   **Same-Turn `ask_question` Tool-First Gate (`is_multi_select: true`):** **Invoke `ask_question` directly in the tool call BEFORE closing your reply.** Never draft D1/D2 tables and end the turn without emitting `ask_question`; keep prose brief or stage complex matrices in `generative_ui` first so the turn never ends text-only. (Use `references/nato-fallback.md` only when `ask_question` is absent.)

## 3. Iterative `/grill-me` Loop & `generative_ui` Integration
- **Visual / Matrix Decisions (`generative_ui` & `archify`):** Load `references/generative-ui.md` (plus `generative_ui`) for UI/layout/theme OR multi-repo/architecture matrices. For system diagrams or one-page explainers, invoke `archify` (check `docs/diagrams/*-architecture.json` first; save `.html` to `%USERPROFILE%\Downloads\`).
- **Dynamic Follow-Up Rounds (Round 2, 3, ...):** After `ask_question` returns the user's picks (including custom `"Other"` text):
  1. Check if those choices **unlocked new downstream decisions, conflicts, or visual/UX trade-offs**.
  2. If yes, open the next round with a 1-line state tracker (`Locked: D1=..., D2=... | Newly Unlocked: D3, ...`), run a fresh **6-lens pushback + `D3/D4` Markdown tables** (plus an updated `generative_ui` preview if UI changed), and immediately call `ask_question` again.
  3. **Convergence:** Stop automatically once no meaningful ambiguities remain (and offer a *"Proceed with recommended defaults for remaining minor details"* option once core architecture is settled).
- **Concrete Plan Handoff:** Summarize the locked decisions, record durable choices/traps in `docs/DECISIONS_AND_TRAPS.md` -> `docs/ARCHITECTURE.md`, and present/execute the concrete implementation plan.
