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
        L2[Purple = Interactive Decisions & Previews]:::gateNode
        L3[Amber = Decisions, Waivers & Traps Bridge]:::bridgeNode
        L4[Teal = Architecture, Code & Harness Sync]:::execNode
        L5[Green = Deduplicated Audits & CI Verification]:::auditNode
    end
```

## File Ownership (Zero Overlap)

| Layer | Canonical File(s) | Responsibility |
| :--- | :--- | :--- |
| **Always-On Core** | `AGENTS.md` | Lean universal rules loaded on every turn (~10 KB). |
| **On-Demand Reference** | `WORKFLOW_REF.md` | Detailed 3-doc graph specs, licensing, `Downloads\` report format, and sync commands. |
| **Interactive Gate** | `skills/interactive-gate/SKILL.md` | Adaptive decision gate: native `ask_question` + `generative_ui` (with offline `SharedLibraries`) + Pros/Cons/Hybrid tables + branching loop, with automatic NATO + `Downloads\` preview fallback. |
| **Code Audits** | `AUDITS.md` + `skills/code-audit/SKILL.md` | 13 focused backend/logic/security/perf/data/architecture/OSS-reuse/intent-vs-execution modules (zero UI overlap). |
| **UI/UX Audits** | `UIUX.md` + `skills/uiux-audit/SKILL.md` | Sole owner of layout, design tokens, Light/Dark WCAG contrast, motion, keyboard/ARIA, and U1–U10 surface parity. |
| **Repo Scaffolding & CI** | `templates/*` + `skills/repo-bootstrap/SKILL.md` | Starter `docs/` (`PRODUCT.md`, `DECISIONS_AND_TRAPS.md`, `ARCHITECTURE.md`), `PROJECT_AGENTS.md`, `ci.yml`, `local-ci.ps1`, shared `validate-repo.py` & `report-ci-failure.py`. |
| **Harness Sync & Prefs** | `sync-all.ps1`, `run-sync.bat`, `run-extract.bat`, `skills/pref-consolidator/SKILL.md` | Links `AGENTS.md` (`SymbolicLink -> HardLink -> copy`) to all 7 harnesses, NTFS junctions for all skills across 5 skill roots, `-Extract` for Section 8 review, and non-interactive Git push. |
| **PC Maintenance** | `skills/free-up-storage/` | Safe Windows storage audit & cleanup workflow (synced alongside dev skills). |

## Quick Commands (Windows)

```powershell
# Sync AGENTS.md, all skills, and push to GitHub
.\run-sync.bat

# Extract Section 8 live preferences into SECTION8_REVIEW.md
.\run-extract.bat
```
