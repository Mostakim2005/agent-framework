# Agents Framework (6-Part System · `Mostakim2005/agent-framework`)

Single source of truth for universal AI coding agent rules, reusable cross-harness skills, repo starter templates, and automated verification scripts across 6 AI coding harnesses (**Antigravity, Codex, OpenCode, DeepSeek Harness, CommandCode, Freebuff**).

**6-Part Architecture:** `Part 1: Master Repo & Harness Sync` -> `Part 2: Decision Framework` -> `Part 3: Action Framework` -> `Part 4: Build, UI/UX & Audit Loop` -> `Part 5: Living Docs & Cross-Repo Sync` -> `Part 6: Verify, Commit, Push & CI`.

## End-to-End Pipeline

```mermaid
flowchart LR
    classDef intentNode fill:#1d4ed8,stroke:#1e3a8a,color:#ffffff
    classDef gateNode fill:#7c3aed,stroke:#5b21b6,color:#ffffff
    classDef bridgeNode fill:#b45309,stroke:#78350f,color:#ffffff
    classDef execNode fill:#0f766e,stroke:#115e59,color:#ffffff
    classDef auditNode fill:#15803d,stroke:#14532d,color:#ffffff

    P([1. Intent<br/>docs/PRODUCT.md]):::intentNode --> G[2. Interactive Gate<br/>skills/interactive-gate]:::gateNode
    G --> D[3. Bridge<br/>DECISIONS_AND_TRAPS.md]:::bridgeNode
    D --> A[4. Execution & Code<br/>docs/ARCHITECTURE.md]:::execNode
    A --> V[5. Audits & CI<br/>AUDITS + UIUX + validate-repo.py]:::auditNode
    V -.->|closure loop| D
    V -.->|sync harnesses| S([6. Cross-Harness Sync<br/>sync-all.ps1]):::execNode

    subgraph Legend["Legend (Pipeline Roles)"]
        L1([Blue = Pure User Intent]):::intentNode
        L2[Purple = Thinking Frameworks, Pushback & Q&A]:::gateNode
        L3[Amber = Decisions, Waivers & Traps Bridge]:::bridgeNode
        L4[Teal = Architecture, Code & Harness Sync]:::execNode
        L5[Green = Deduplicated Audits & CI Verification]:::auditNode
    end
```

## File Ownership (Zero Overlap)

| Layer | Canonical File(s) | Responsibility |
| :--- | :--- | :--- |
| **Always-On Core** | `AGENTS.md` + `docs/ARCHITECTURE.md` + `docs/DECISIONS_AND_TRAPS.md` | Lean universal rules routed by tool presence (no per-harness overlays), paired with framework architecture, tombstones, and [docs/SKILL_INTAKE.md](docs/SKILL_INTAKE.md). |
| **Interactive Gate** | `skills/interactive-gate/SKILL.md` + `references/` | Capability-routed Path B decision gates (Look Before You Ask, Skill Proposal Check, `thinking-lenses` constructive pushback, `D1`/`D2` tables paired with host structured picker or NATO text fallback), plus on-demand `generative-ui.md` and `nato-fallback.md`. |
| **Thinking Lenses** | `skills/thinking-lenses/SKILL.md` | 8 shared reasoning lenses (incl. Hole in the Bucket, Fit to Context) for plans, pushback, and self-checks on any task. |
| **Code, Perf & ROI** | `skills/code-audit/` (`references/AUDITS.md`, `references/security-supplement.md`) + `skills/app-optimize/` (`references/web-vitals-seo.md`) + `skills/code-intel/` | 14 focused audit modules + OWASP/threat-model supplement, proactive build-time app optimization & Web Vitals/SEO, and GitNexus/Serena code intelligence (`code-intel`). |
| **UI/UX Craft & Audits** | `skills/uiux-audit/` (`references/UIUX.md` + `references/<domain>/`) | Sole owner of UI/UX craft and U1–U10 surface parity: silent **Build-Time Craft Mode** (6 merged domain playbooks: accessibility, layout, writing, typography, colors, UI/motion) and full **Audit Mode** (`Downloads\` reports). |
| **Repo Scaffolding & CI** | `templates/*` + `skills/repo-bootstrap/SKILL.md` | Starter `docs/` (`PRODUCT.md`, `DECISIONS_AND_TRAPS.md`, `ARCHITECTURE.md`, optional `diagrams/overview.md`, `RUNBOOK.md`), `PROJECT_AGENTS.md` (with `Integrates With:`), `doctor.py` + `doctor.bat`, `ci.yml`, `local-ci.ps1`, `validate-repo.py` (hard-blocks `TEMP_*.md` & `HANDOVER.md`), `report-ci-failure.py`. |
| **Milestone Ops, Sync & Ecosystem** | `skills/ops-kit/SKILL.md`, `skills/repo-sync/SKILL.md`, `skills/upstream-merge/SKILL.md`, `skills/ecosystem/SKILL.md`, `skills/opencode-model-selector/SKILL.md`, `skills/handover/SKILL.md`, `skills/ci-reports/SKILL.md`, `skills/stem-lab-builder/SKILL.md`, `skills/alexandria-library/SKILL.md` | Milestone durable `docs/RUNBOOK.md` + `scripts/doctor.py`, unified code-to-docs sync (`docs_update.py` incremental impact/RAG + `check_sync.py` drift/template parity + `TEMP_SYNC_*.md` / `TEMP_*.md`), local app/CLI/SharedLibraries discovery, MCP sync & health (`ecosystem_tool.py`, `sync_mcps.py`, `ecosystem_doctor.py`, `ecosystem_common.py`), OpenCode picker model probing/dedupe/hide/restore (`probe_models.py`, `dedupe_models.py`, `restore_models.py`), disposable `HANDOVER.md` snapshots, `Downloads\` CI failure reports, modular `EE STEM Lab` topic animation/schematic/RAG-grounded web labs, and `E:\Books` Alexandria catalog/Z-Library (`zacc` + `zlib`) automation. |
| **Harness Sync, Inventory, Hooks & CI** | `sync-manifest.json`, `inventory/*.json`, `vendor/`, `hooks/`, `scripts/checkpoint.py`, `scripts/nightly.py`, `sync-all.ps1`, `run-sync.bat`, `run-extract.bat`, `scripts/ci_validate.py`, `tests/` | Single shared `~/.agents/skills` delivery root, JSON ledgers (`skills.json`, `plugins.json`, `project-types.json`), 3-layer automation (`hooks/antigravity.hooks.json` + `checkpoint.py`, global `~/.git-hooks/`, `nightly.py`), pluggable MCP adapters, dynamic CI validation, and centralized stdlib `tests/`. |
| **PC Maintenance, Device Ops, Notes & Handoff** | `skills/free-up-storage/`, `skills/windows-perf-net-triage/`, `skills/power-profiles/`, `skills/targeted-av-scan/`, `skills/android-wireless/`, `skills/markdown-organizer/`, `skills/live-progress/`, `skills/gemini-web/`, `skills/last30days/`, `plugins/llm/`, `plugins/blender-skills/`, `scripts/export-pc-snapshot.ps1` | Safe Windows storage cleanup, Windows network-cap/disk/port triage, CPU frequency/boost profiles (`power_profiles.py`), targeted Defender scanning (`targeted_av_scan.py`), wireless ADB bridge (`adb_wireless.py`), lossless Markdown/Obsidian deduplication (`md_audit.py` / `md_audit/`), two-level ASCII progress (`progress_tracker.py`), two-way Gemini Web Repomix/patch handoff (`gemini-web`), last-30-days social/web research (`last30days`), LLM effort comparator (`plugins/llm/`), 28-skill Blender 5.2+/5.3 pipeline (`plugins/blender-skills/`), and secret-free New-PC restore snapshots into private `Mostakim2005/pc-manager`. |
| **Project-Type Skills** | `project-skills/*` + `inventory/project-types.json` | Master copies of project-type skills (`game-optimize`, `stem-lab-builder`, `alexandria-library`) bound by generic `projectTypes` (`game-dev`, `stem-lab`, `library-catalog`) in `ecosystem-registry.json` and mirrored into `<repo>\.agents\skills\`. |

## Visualizing Agents Framework (Repo-Local Directive)
*(Applies strictly to this repository.)* Whenever the user asks to visualize, update, or create an architecture diagram for `.agent-framework` after changes, always present both options via `skills/interactive-gate/SKILL.md`:
1. **(Recommended) Update & re-render from the current 6-Part Archify baseline** (`docs/diagrams/agent-framework-architecture.json`) — keeps Part 1–6 naming consistent and saves the rendered standalone HTML to `%USERPROFILE%\Downloads\` (never commit `.html` files into the repo).
2. **Generate a fresh architecture diagram from scratch** — redesigns the layout/sections from live repo files.

## Quick Commands (Windows)

```powershell
# Run 6-stage Agents Framework coherence doctor (see docs/RUNBOOK.md)
.\doctor.bat

# Sync AGENTS.md, all skills, doc-graph, and push to GitHub
.\run-sync.bat

# Extract Section 8 live preferences into SECTION8_REVIEW.md
.\run-extract.bat
```
