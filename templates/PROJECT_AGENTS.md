# Project Operating Instructions (`AGENTS.md`)
> **Scope:** Repo-specific facts only (inherits universal workflow from global `AGENTS.md` — never duplicate it here).

## 1. Repository Identity & Stack
* **Project Name:** [Repo Title Case — or exact upstream casing for forks, e.g., DeepTutor]
* **Verification Mode:** `[GitHub-First (Remote Configured)]` *(or `[Top-Secret Local-Only — NO REMOTE]`)*
* **Runtime / Language:** [e.g., Node.js v20+, TypeScript 5+, Electron 30]
* **Framework / Host:** [e.g., Vue 3 + Tailwind CSS]
* **Target OS / Build Output:** [e.g., Windows x64 portable .exe]
* **Shared Libraries & Local Ports:** [None, or specific `%LOCALAPPDATA%\SharedLibraries` assets / `ecosystem-registry.json` ports used by this repo]

## 2. Verification & Build Commands
* **Format & Lint:** `npm run lint`
* **Static Type Check:** `npm run typecheck`
* **Unit Tests:** `npm run test:unit`
* **Integration Tests:** `npm run test:integration`
* **E2E / UI Tests:** `npm run test:e2e`
* **Security & Secret Scan:** `npm audit --audit-level=high`
* **Build & Smoke Test:** `npm run build`
* **Structure & Hygiene:** `python scripts/validate-repo.py`

## 3. Repository Layout
* `src/` — [1-line map of key source modules]
* `scripts/` — Shared `validate-repo.py` and `report-ci-failure.py` CI helpers
* `docs/` — `PRODUCT.md` (Intent), `DECISIONS_AND_TRAPS.md` (Choices & Traps), `ARCHITECTURE.md` (Execution), and optional human-only `DIAGRAMS.md` (on request)

## 4. Critical Trap Warnings (1-Line Pointers)
*(Full rationale and optional `file :: symbol` anchors live in `docs/DECISIONS_AND_TRAPS.md`.)*
* **Trap Name:** [1-line stop sign — see `docs/DECISIONS_AND_TRAPS.md`]
