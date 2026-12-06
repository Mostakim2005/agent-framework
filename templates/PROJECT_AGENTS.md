# Project Operating Instructions (`AGENTS.md`)
> **Scope:** Repo-specific facts only (inherits universal workflow from global `AGENTS.md` — never duplicate it here).

## 1. Run & Recover (Quickstart for Humans & Low-Quota Models)
* **Start / Stop:** `.\start.bat` | `.\stop.bat`
* **Health & Diagnostics:** `.\doctor.bat` (or `.\doctor.bat --json` for structured output)
* **Full Runbook & CLI Guide:** `docs/RUNBOOK.md` *(created/updated at milestones via `ops-kit`)*
* **If Broken:** Run `.\doctor.bat` first; check Section 5 traps below before changing code.

## 2. Repository Identity & Stack
* **Project Name:** [Repo Title Case — or exact upstream casing for forks, e.g., DeepTutor]
* **Verification Mode:** `[GitHub-First (Remote Configured)]` *(or `[Top-Secret Local-Only — NO REMOTE]`)*
* **Runtime / Language:** [e.g., Node.js v20+, TypeScript 5+, Electron 30]
* **Framework / Host:** [e.g., Vue 3 + Tailwind CSS]
* **Target OS / Build Output:** [e.g., Windows x64 portable .exe]
* **Shared Libraries & Local Ports:** [None, or specific `%LOCALAPPDATA%\SharedLibraries` assets / `ecosystem-registry.json` ports used by this repo]
* **Integrates With:** [None, or sibling repos / shared contracts that depend on this repo's API, CLI, schema, or ports]

## 3. Verification & Build Commands
*(Keep the active stack's commands and remove unused stack examples: Python: `uv run ruff check . && uv run ruff format --check .`, `uv run pyright`, `uv run pytest`; TypeScript: `npx biome check .`, `npx tsc --noEmit`, `npx vitest run`; Go: `gofmt -l . && golangci-lint run`, `go vet ./...`, `go test -race ./...`, `govulncheck ./...`.)*
* **Format & Lint:** `npm run lint`
* **Static Type Check:** `npm run typecheck`
* **Unit Tests:** `npm run test:unit`
* **Integration Tests:** `npm run test:integration`
* **E2E / UI Tests:** `npm run test:e2e`
* **Security & Secret Scan:** `npm audit --audit-level=high`
* **Build & Smoke Test:** `npm run build`
* **Structure & Hygiene:** `python scripts/validate-repo.py`
* **Doc Impact Check:** `python "%USERPROFILE%\.agent-framework\skills\repo-sync\scripts\doc_graph.py" impact --git-diff .`

## 4. Repository Layout
* `src/` — [1-line map of key source modules]
* `scripts/` — `validate-repo.py`, `report-ci-failure.py`, and milestone `doctor.py` + `doctor.bat` (`ops-kit`)
* `docs/` — `PRODUCT.md` (Intent), `DECISIONS_AND_TRAPS.md` (Choices & Traps), `ARCHITECTURE.md` (Execution), optional `modules/` (kebab-case `<topic>.md` such as `implementation-plan.md` and domain deep-dives), optional milestone `RUNBOOK.md` (Ops/CLI), and optional human-only `diagrams/` (versioned Mermaid `.md` or Archify `.json` specs; rendered `.html` stays disposable in `%USERPROFILE%\Downloads\`)

## 5. Critical Trap Warnings (1-Line Pointers)
*(Full rationale and optional `file :: symbol` anchors live in `docs/DECISIONS_AND_TRAPS.md`.)*
* **Trap Name:** [1-line stop sign — see `docs/DECISIONS_AND_TRAPS.md`]
