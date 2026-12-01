# Project Operating Instructions (`AGENTS.md`)
> **Scope:** Repo-specific facts only (inherits universal workflow, Intent → Bridge → Execution docs protocol, CI/local-CI rules, audits, and `Downloads\` report routing from global `AGENTS.md` — never duplicate them here).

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
* **Structure & Doc Parity:** `python scripts/validate-repo.py`

## 3. Repository Layout
* `src/` — [1-line map of key source modules]
* `scripts/validate-repo.py` — Shared UTF-8, doc header, cross-link, and `::` anchor validator
* `docs/` — `PRODUCT.md` (Intent) → `DECISIONS_AND_TRAPS.md` (Bridge) → `ARCHITECTURE.md` (Execution)

## 4. Critical Trap Pointers (1-Line Warnings Only)
*(Full rationale and `Protected Code Anchors` live exclusively in `docs/DECISIONS_AND_TRAPS.md`.)*
* **`[TRAP: Descriptive-Trap-Name]`:** [1-line stop sign — see `docs/DECISIONS_AND_TRAPS.md`]
