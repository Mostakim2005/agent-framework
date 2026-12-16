# Architectural Decisions, Waivers & Landmines (`DECISIONS_AND_TRAPS.md`)
Records key architectural pivots, rejected approaches, intentional audit/UI waivers, and do-not-touch engineering traps. *(Keep 1-line warnings for critical traps in root `AGENTS.md`.)*

## 1. Architectural Decisions, Pivots & Waivers

### Decision Title
* **Status:** Active *(or `Superseded by <Decision Title>` — keep history, never silently delete)*
* **Provenance:** `[Explicit]` user decision *(or Verified via `<test/benchmark>`)*
* **Decision Maker:** Human *(or Agent — Approved by Human)*
* **Rejected / Waived:** [Failed path, rejected OSS library, or waived UI surface and why]
* **Chosen:** [Active architecture or lean surface kept, and why it works safely]

## 2. Do-Not-Touch Engineering Landmines (Traps)

### Trap Title
* **Strict Rule:** **NEVER** [state exact action to avoid, e.g., bind server to `0.0.0.0` or skip atomic temp-file writes].
* **Why This Trap Exists:** [Explain the hidden OS, framework, or concurrency interaction discovered during development or an audit.]
* **Protected Code Anchors (Optional):**
  * `src/path/file.ts :: protectedFunctionOrGuardName`
