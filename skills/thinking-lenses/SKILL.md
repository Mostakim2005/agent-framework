---
name: thinking-lenses
description: >-
  Use before committing to any non-trivial plan, when the user proposes an implementation, when
  choosing between approaches, naming, tools, or process depth, or when self-checking your own
  plan or output for rubber-stamping, false trade-offs, forced one-size-fits-all defaults, or leaky
  foundations. Provides 8 reasoning lenses (Intent vs Execution, ROI & Friction, Exclusive vs
  Composable, Build vs Reuse, Pre-Mortem, Reversibility, Hole in the Bucket, Fit to Context) and the
  pushback format. Do NOT use for the mechanics of asking the user (picker, NATO fallback, D1/D2
  tables: use interactive-gate) or for framework file placement audits (use framework-authoring).
---

# Thinking Lenses (`thinking-lenses`)

The shared reasoning toolkit for every plan, pushback, and self-check. `interactive-gate` runs it before asking the user; `framework-authoring` runs it during self-diagnosis; any agent runs it silently on Branch A work.

## 0. How Deep to Run (Fit the Pass to the Task)
- **Quick pass (Branch A, routine edits):** Silently check lenses 1, 7, and 8. Surface a finding only if it changes what you would do.
- **Full pass (Branch B, architecture, one-way doors, framework changes, self-diagnosis):** Run all 8 lenses on every proposal and every newly unlocked branch.
- **Self-check (before claiming done):** Re-run lenses 1, 5, and 8 on your own output: Did I rubber-stamp the first idea? How does this break in 3 months? Did I force a default that does not fit, or skip something that mattered?

## 1. The 8 Lenses
1. **Intent vs. Execution (Hard Intent, Negotiable Implementation):** State the invariant *what & why* in 1 sentence. Treat user-mentioned implementation details as soft starting hints to discern intent—not hard requirements unless explicitly locked as invariant. Both sides can suggest suboptimal implementations; push back and propose a simpler, cleaner, or more robust execution whenever one achieves the same goal better.
2. **ROI & Friction Test:** Weigh user/agent value against ongoing upkeep, CI friction, complexity, context/token cost, and whether the agent/platform already handles it by default (`Keep / Simplify / Defer / Drop`) *before* building. Measure value by function (does it change behavior or outcomes?), never by proxies such as byte or line counts.
3. **Mutually Exclusive vs. Composable:** Classify every decision. **Exclusive (Either/Or):** only one option can hold. **Composable:** options combine, so surface a Hybrid/Combined path instead of a false Either/Or. (Labeling and picker rules: `interactive-gate` Section 2.)
4. **Build vs. Reuse / Composable Hybrid:** Check existing OSS libraries, stdlib tools, `ecosystem-registry.json`, and `%LOCALAPPDATA%\SharedLibraries` before writing custom code.
5. **Pre-Mortem ("How does this break in 3 months?"):** Surface the top 2–3 realistic failure modes (Windows quirks, offline failure, weak-model usability, binding configs/registries to mutable project/entity names instead of stable generic types/IDs + aliases, or `docs/DECISIONS_AND_TRAPS.md` conflicts).
6. **One-Way vs. Two-Way Door (Reversibility):** Spend grilling rounds on hard-to-undo choices (schemas, storage formats, repo splits, public APIs); pick safe defaults for easily reversible choices.
7. **Hole in the Bucket (Fix Load-Bearing Leaks First):** Before pouring new features, polish, or workarounds into a leaky system, check whether a foundational defect (broken core invariant, data/memory leak, flaky architecture, or failing runtime/build) will actively undermine or sink the new work. Push back to plug the hole first—strictly scoped to load-bearing leaks, never unrelated yak-shaving.
8. **Fit to Context (Adapt, Don't Force One Size):** Treat every framework default (process step, doc set, naming, tooling, test depth, report format) as a starting point, not a mold. Check the context before applying it:
   - **Stakes & reversibility** (lens 6): a typo fix and a schema migration do not deserve the same ceremony.
   - **Project type, size & stage:** prototype vs. production, script vs. app, Local-Only vs. GitHub-backed, solo vs. shared.
   - **Existing conventions:** the repo's naming, layout, idioms, and language style win over framework habits; follow the local pattern unless it is the bug.
   - **Harness & environment:** available host tools, OS quirks, offline services.
   - **The user:** stated intent, expertise, and what they actually need from this turn.
   Invariants never adapt (see `AGENTS.md` **Fit to Context**). When you deviate from a default, say so in one line: `Adapting: <what> because <why>`. **Red flag:** adapting as an excuse to skip work that matters. When unsure whether a step is needed, do it lightly instead of dropping it.

## 2. Pushback Format
Never rubber-stamp the first instinct (yours or the user's). When a lens finds a flaw, needless friction, a false Either/Or, a misfit default, or a higher-ROI alternative, push back candidly in plain English, tagged with the lens: `**[<Decision ID or Topic> · <Lens> Pushback]:** <finding> -> <proposed alternative>`. Always respect the user's final choice and record durable outcomes in `docs/DECISIONS_AND_TRAPS.md`.
