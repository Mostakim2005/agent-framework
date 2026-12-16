---
name: interactive-gate
description: >-
  Use on Path B tasks when requirements are ambiguous, 2+ architectural/UX directions exist, a
  choice is a one-way door, or the user asks for an interactive 7-lens decision alignment. Runs
  Look-Before-You-Ask, 7-lens constructive pushback, skill proposal checks, 1-to-1 D1/D2 tables
  paired with the active harness's capability-routed decision gate (structured picker, grilling,
  inline/standalone preview, or NATO text fallback). Do NOT use on clear Path A bug fixes or routine edits.
---

# Capability-Routed Interactive Gate (`interactive-gate`)

Guides Path B planning, architectural decisions, and UI/UX choices in **simple, plain English** so misdirection, bloat, and false trade-offs are caught **before** writing code.

## 0. Capability Routing (`harnesses/<id>.md`)
Route every decision gate by checking the active harness's capabilities (see `harnesses/<id>.md` and `sync-manifest.json`):

| Capability / Condition | Routing Behavior |
| :--- | :--- |
| **`structured_question: true`** | Always invoke the host's structured question tool (see `harnesses/<id>.md`) with multi-select enabled (`multi_select_question: true`) as your primary action in the **same turn** as any `D1`/`D2` table so the user can pick options and add custom notes interactively. Call the picker tool directly in the turn rather than stopping with text-only options. |
| **`inline_html_ui: true`** (visuals/matrices) | Load `references/generative-ui.md` and render a compact interactive widget **above** the decision gate using identical `D1`/`D2` IDs and Option Labels. |
| **`inline_html_ui: false`** (visuals requested) | Save a self-contained HTML preview to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` (or Mermaid / Before->After table). |
| **`slash_commands` includes grilling** | Note that slash commands are user-only shortcuts the agent cannot invoke directly; run the `Locked: D1=... \| Newly Unlocked: D3...` grilling loop directly via `structured_question` (or NATO fallback) and optionally suggest the host's grilling command (see `harnesses/<id>.md`) to the user. |
| **`structured_question: false`** (text-only) | Load `references/nato-fallback.md` and emit the **Single-Pass Merged NATO Agenda** (`ALPHA`, `BRAVO`, ...) with `[Pick One]` / `[Multiple]` / `[Yes / No]` / `[Confirm]` tags. |

## 1. Pre-Build Thinking Frameworks & Constructive Pushback (Run Every Round)
- **Look Before You Ask:** Read referenced files, `docs/`, and connected code *before* your first Path B question—never ask the user what the repo or their context already answers.
- **Skill Proposal Check:** When 2+ skills overlap or a specialized skill applies to a Path B task, propose the candidate skill(s) for user confirmation alongside the decision round.
- **Active Pushback Rule:** Never rubber-stamp the user's first instinct. Test every proposal and newly unlocked branch against the 7 lenses below. Whenever a lens spots a flaw, unnecessary friction, false Either/Or, or higher-ROI alternative, **push back candidly in plain English** with the decision tag (e.g., `**[D2 · ROI / Friction Pushback]:** ...`) while always respecting the user's final choice.
- **7 Embedded Lenses:**
  1. **Intent vs. Execution (Hard Intent, Negotiable Implementation):** State the invariant *what & why* in 1 sentence. Treat user-mentioned implementation details as soft starting hints to discern intent—not hard requirements unless explicitly locked as invariant. Both sides can suggest suboptimal implementations; push back and propose a simpler, cleaner, or more robust execution whenever one achieves the same goal better.
  2. **ROI & Friction Test:** Weigh user/agent value against ongoing upkeep, CI friction, complexity, context/token cost, and whether the agent/platform already handles it by default (`Keep / Simplify / Defer / Drop`) *before* building.
  3. **Mutually Exclusive vs. Inclusive Check:** Classify every decision explicitly while enabling multi-select when `multi_select_question: true` so the user can pick an option AND type extra context/caveats simultaneously:
     - **Mutually Exclusive (Either/Or):** Label `(Exclusive — pick 1 + optional Other notes)` and omit Hybrid from the comparison table.
     - **Mutually Inclusive / Composable:** Label `(Composable)` and surface a Hybrid/Combined path instead of a false Either/Or.
  4. **Build vs. Reuse / Composable Hybrid:** Check existing OSS libraries, stdlib tools, `ecosystem-registry.json`, and `%LOCALAPPDATA%\SharedLibraries` before writing custom code.
  5. **Pre-Mortem ("How does this break in 3 months?"):** Surface the top 2–3 realistic failure modes (Windows quirks, offline failure, weak-model usability, or `docs/DECISIONS_AND_TRAPS.md` conflicts).
  6. **One-Way vs. Two-Way Door (Reversibility):** Spend grilling rounds on hard-to-undo choices (schemas, storage formats, repo splits, public APIs); pick safe defaults for easily reversible choices.
  7. **Hole in the Bucket (Fix Load-Bearing Leaks First):** Before pouring new features, polish, or workarounds into a leaky system, check whether a foundational defect (broken core invariant, data/memory leak, flaky architecture, or failing runtime/build) will actively undermine or sink the new work. Push back to plug the hole first—strictly scoped to load-bearing leaks, never unrelated yak-shaving.

## 2. Clear Pairing (`Analysis + Table/Bullets + Preview <-> Gate`)
1. **Multi-Decision Forks (2+ decisions or 3+ options):** Use `### D1: <Short Title> (Exclusive)` or `(Composable)` and a compact table (`Option | Pros | Cons | Hybrid / Notes`, omitting `Hybrid / Notes` on Exclusive).
2. **Simple 1-Question Forks:** Concise bulleted trade-offs paired directly with the active decision gate.
3. **Matching Labels:** Use identical Option Labels across prose, visual preview, and picker (prefix top pick with `(Recommended) ` + 1-line `— what this does` hint).

## 3. Iterative Convergence & Plan Handoff
- After each user reply, check whether choices unlocked downstream decisions or conflicts. If yes, open the next round with `Locked: D1=... | Newly Unlocked: D3...`, run a fresh 7-lens check + `D3/D4` table, and re-invoke the gate.
- Stop once no meaningful ambiguities remain (offer *"Proceed with recommended defaults for remaining minor details"* once core architecture is locked), record durable choices/traps in `docs/DECISIONS_AND_TRAPS.md` -> `docs/ARCHITECTURE.md`, and execute.
