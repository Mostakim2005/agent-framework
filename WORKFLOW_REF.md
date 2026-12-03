# Universal Workflow & Skill Index (`WORKFLOW_REF.md`)
Compact fallback index paired with `AGENTS.md`. Each procedure has **one canonical owner** under `%USERPROFILE%\.agent-templates\skills\` so rules never drift.

## 1. Plain-Markdown `docs/` Roles
- `docs/PRODUCT.md` — **Intention (What & Why, Invariant):** Vision, UX feel, active features (`Verified By:`), and wishlist.
- `docs/DECISIONS_AND_TRAPS.md` — **Bridge (Choices & Landmines):** Architectural pivots, rejected approaches, waivers, and do-not-touch engineering traps.
- `docs/ARCHITECTURE.md` — **Execution (How, Replaceable):** System overview, tech stack rationale, core subsystems/flows, optional `` `path/to/file.ext :: symbolName` `` anchors, and extension recipes.
- `docs/diagrams/` — **Human-Only Visuals (Optional):** Created/updated only when explicitly requested (Mermaid `.md` default; `.canvas`/`.svg`/`.png` when justified; never `.html`).
- `docs/RUNBOOK.md` — **Milestone Ops & CLI Guide (Optional):** Built at milestones via `skills/ops-kit/SKILL.md`.
- `HANDOVER.md` — **Disposable Mid-Task Snapshot (Optional):** Built via `skills/handover/SKILL.md` for model/quota swaps; delete when done.
- **Rules:** Read `docs/` directly (even if large). Use plain Markdown headings (no tag DSL or stored line numbers). Update `docs/` only when user-facing behavior, architecture, or a real trap changes.

## 2. Canonical Skill Directory (`%USERPROFILE%\.agent-templates\skills\`)
- `interactive-gate/SKILL.md` — Unified Path B gate combining the 6 pre-build thinking frameworks & pushback, 1-to-1 `D1`/`D2` Markdown tables, mandatory `ask_question`, iterative `/grill-me` follow-ups, and `generative_ui` previews (`references/generative-ui.md`, `references/nato-fallback.md`).
- `repo-bootstrap/SKILL.md` — New repo scaffolding/upgrades, `templates/*`, repo naming, flexible PolyForm licensing, `THIRD_PARTY_NOTICES.md`, `%LOCALAPPDATA%\SharedLibraries`, and `ecosystem-registry.json`.
- `repo-sync/SKILL.md` — Git doc-staleness (`>=5` non-doc commits or `vX.Y.Z` tag bumps), `file :: symbol` / script interconnectedness, and `.agent-templates` parity checker + auto-updater (`scripts/check_sync.py`).
- `markdown-organizer/SKILL.md` — Lossless Markdown/Obsidian deduplication, multi-version merge, broken-syntax repair, `.bak` audit-gated cleanup, and token reporting (`scripts/md_audit.py`; defers code-anchored repo `docs/` to `repo-sync`).
- `ecosystem/SKILL.md` — Searches and updates `ecosystem-registry.json`, `SharedLibraries\libraries.json`, and `%USERPROFILE%\.local\bin` via `scripts/ecosystem_tool.py`, and syncs Core Dev + local ecosystem MCPs via `scripts/sync_mcps.py`.
- `ops-kit/SKILL.md` — Milestone `docs/RUNBOOK.md` (with Targeted Test & Smoke Matrix + Weak-Model Task Playbooks), CLI navigation guides, starter `templates/doctor.py` + `doctor.bat` (`--json`/`--smoke`/`--report`), `scripts/ecosystem-doctor.py`, multi-app `ECOSYSTEM_GUIDE.md`, and optional human-only Mermaid diagrams.
- `handover/SKILL.md` — Disposable <=40-line `HANDOVER.md` snapshot and weak-model / low-quota fallback mode.
- `ci-reports/SKILL.md` — Disposable `Downloads\` report naming, `gh run download` workflow, and 5-part patch-ready CI/audit report format.
- `pref-consolidator/SKILL.md` — Section 8 preference routing/consolidation and on-demand harness sync (`sync-all.ps1` / `run-sync.bat` / `run-extract.bat`).
- `code-audit/SKILL.md` (`AUDITS.md`) — 14-module code, security, perf, data-integrity, OSS-reuse, intent-vs-execution, and docs/codebase ROI audits.
- `uiux-audit/SKILL.md` (`UIUX.md`) — Visual craft, WCAG AA/AAA Light/Dark contrast, layout, motion, keyboard/ARIA, and surface parity.
