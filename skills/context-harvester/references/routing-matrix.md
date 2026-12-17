# Context Harvester — Routing Matrix & Proposal Templates

## 1. One-Fact-One-Layer Routing Matrix

Every surviving insight from the 4-Gate Capture Filter maps to **exactly one** canonical destination:
For framework-level homes (Global `AGENTS.md`, `hooks/`/`checkpoint.py`, skill, `references/`, script), the Placement Rubric in `skills/framework-authoring/SKILL.md` is canonical.

| Captured Insight | Target Destination | Write Policy |
| :--- | :--- | :--- |
| Deterministic code/style/safety rule | **Linter / Formatter / Type Rule / Unit Test** | Prefer automated enforcement over Markdown prose. |
| Cross-project universal workflow, style, or tool rule | **Global `AGENTS.md`** (`%USERPROFILE%\.agent-framework\AGENTS.md`) | Human approval mandatory via `interactive-gate`; fold concisely into Steps 1–7 and sync via Mode 3 (`sync-all.ps1`). |
| Repo commands, hard constraints, repo map, 1-line trap pointers | **Project `./AGENTS.md`** | Pointers, not payloads. Never duplicate Global `AGENTS.md`. |
| Product vision, active features (`Verified By:`), **Non-Goals**, wishlist | **`docs/PRODUCT.md`** | Update in place on scope pivots; record explicit **Non-Goals** to stop scope creep. |
| Trade-offs, chosen vs. rejected options (**Tombstones**), failed experiments, traps | **`docs/DECISIONS_AND_TRAPS.md`** | **Append/supersede** (never silently delete prior decisions; never create a separate `docs/adr/` directory). |
| Current system topology, stack, flows, recipes ("how it works now") | **`docs/ARCHITECTURE.md`** | Overwrite stale state to match live code; use `file :: symbol` anchors (never line numbers). |
| Deep schema specs, edge cases, API contracts for one subsystem | **`docs/modules/<kebab-case>.md`** | Loaded just-in-time via a 1-line pointer in Project `./AGENTS.md`. |
| Edge case, bug fix, or better step for an automated workflow | **Existing `skills/<name>/SKILL.md` or `references/`** | Patch the owning skill instead of adding rules to `AGENTS.md`. |
| Repeatable multi-step workflow across tasks/projects | **New Skill (`skills/<kebab-name>/`)** | Apply the **Rule of Three** (repeats 2–3x or complex standalone); follow `skills/framework-authoring/SKILL.md`. |

## 2. Decision / Tombstone Snippet (`docs/DECISIONS_AND_TRAPS.md`)

```markdown
### <Short Decision Title>
* **Status:** Active *(or `Superseded by <New Decision Title>`)*
* **Provenance:** `[Explicit]` user decision *(or Verified via `<test/benchmark>`)*
* **Decision Maker:** Human *(or Agent — Approved by Human)*
* **Rejected / Waived (Tombstones — Do Not Re-Propose):** [Option A failed because ...; Option B rejected because ...]
* **Chosen:** [Active choice and why it works safely]
```

## 3. Diff-First Consolidation Proposal Table

Present this compact table alongside the `skills/interactive-gate/SKILL.md` approval gate before applying edits:

| # | Target File | Action | Provenance | Proposed Snippet / Change | Rationale |
| :---: | :--- | :--- | :---: | :--- | :--- |
| 1 | `docs/DECISIONS_AND_TRAPS.md` | Append / Supersede | `[Explicit]` | `...` | Prevents repeating dead end |
