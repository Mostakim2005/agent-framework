# Agent Templates (`Mostakim2005/agent-templates`)

Single source of truth for universal AI coding agent rules, reusable cross-harness skills, repo starter templates, and automated verification scripts across 7 AI coding harnesses (**Antigravity, Claude Code, Codex, OpenCode, DeepSeek Harness, CommandCode, Freebuff**).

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
| **Always-On Core** | `AGENTS.md` | Lean universal rules loaded on every turn: Path A/B/C triage, Tool Routing Order, repo classification, server lifecycle, and skill pointers. |
| **Fallback Skill Index** | `WORKFLOW_REF.md` | Compact index of plain-Markdown `docs/` roles (`PRODUCT.md`, `DECISIONS_AND_TRAPS.md`, `ARCHITECTURE.md`, optional `diagrams/`, `RUNBOOK.md`, `HANDOVER.md`) and canonical skills. |
| **Interactive Gate** | `skills/interactive-gate/SKILL.md` + `references/` | Path B pre-build thinking frameworks (Intent-vs-Execution, ROI/Friction, Exclusive-vs-Inclusive, OSS Reuse, Pre-Mortem, Reversibility), constructive pushback, `ask_question`, plus on-demand `generative-ui.md` and `nato-fallback.md`. |
| **Code & ROI Audits** | `AUDITS.md` + `skills/code-audit/SKILL.md` | 14 focused modules covering bugs, security (Cloudflare 6-phase), perf, data integrity, OSS reuse, intent-vs-execution, and docs/codebase ROI (zero UI overlap). |
| **UI/UX Audits** | `UIUX.md` + `skills/uiux-audit/SKILL.md` | Sole owner of layout, design tokens, Light/Dark WCAG contrast, motion, keyboard/ARIA, and U1–U10 surface parity. |
| **Repo Scaffolding & CI** | `templates/*` + `skills/repo-bootstrap/SKILL.md` | Starter `docs/` (`PRODUCT.md`, `DECISIONS_AND_TRAPS.md`, `ARCHITECTURE.md`, optional `diagrams/overview.md`, `RUNBOOK.md`), `PROJECT_AGENTS.md`, `doctor.py` + `doctor.bat`, `ci.yml`, `local-ci.ps1`, `validate-repo.py`, `report-ci-failure.py`. |
| **Milestone Ops, Sync & Ecosystem** | `skills/ops-kit/SKILL.md`, `skills/repo-sync/SKILL.md`, `skills/ecosystem/SKILL.md`, `skills/handover/SKILL.md`, `skills/ci-reports/SKILL.md` | Milestone `docs/RUNBOOK.md` + `scripts/doctor.py` + `ecosystem-doctor.py`, git/template staleness & parity checks (`check_sync.py`), local app/CLI/SharedLibraries discovery (`ecosystem_tool.py`), disposable `HANDOVER.md` snapshots, and `Downloads\` CI failure reports. |
| **Harness Sync & Prefs** | `sync-all.ps1`, `run-sync.bat`, `run-extract.bat`, `skills/pref-consolidator/SKILL.md` | Links `AGENTS.md` (`SymbolicLink -> HardLink -> copy`) to all 7 harnesses, NTFS junctions for all skills across 5 skill roots, `-Extract` for Section 8 review, and non-interactive Git push. |
| **PC Maintenance & Notes** | `skills/free-up-storage/`, `skills/markdown-organizer/` | Safe Windows storage audit/cleanup workflow and lossless Markdown/Obsidian deduplication, syntax repair, and audit-gated `.bak` cleanup (`md_audit.py`). |

## Quick Commands (Windows)

```powershell
# Sync AGENTS.md, all skills, and push to GitHub
.\run-sync.bat

# Extract Section 8 live preferences into SECTION8_REVIEW.md
.\run-extract.bat
```
