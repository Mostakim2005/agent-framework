# System Architecture (`ARCHITECTURE.md`)
How the app currently fulfills `docs/PRODUCT.md` intent (replaceable execution method): system overview, tech stack rationale, core subsystems/flows, optional `file :: symbol` anchors, and extension recipes. *(For optional human-only visuals, see `docs/diagrams/` when requested.)*

## 1. High-Level System Overview
[2–3 plain-English sentences explaining how the user interface, core logic, and storage connect from start to finish.]

## 2. Tech Stack & Why We Chose It

| Layer | Tool / Library | Plain-English Reason Why |
| :--- | :--- | :--- |
| Host / UI | [e.g., Electron + Vue 3] | [1-sentence practical reason] |

## 3. Core Subsystems & Feature Flows

### Subsystem or Flow Name
* **Overview:** [2–3 plain-English sentences explaining where the flow begins, how components interact, how errors are handled, and what output the user sees.]
* **Code Anchors (Optional):**
  * `src/path/file.ts :: entryFunctionName`
  * `src/path/file.ts :: childHandlerName`

## 4. Recipes: How to Add New Things Safely
* **To add a new [Feature/Step/Template]:**
  1. Edit `src/path/fileA.ts :: registryOrFactory`
  2. Wire handler in `src/path/fileB.ts :: handlerName` and add test coverage in `docs/PRODUCT.md` (`Verified By:`)

## 5. Productizable Interop Standard (Ports & Adapters)
* **Core Speaks Open Standards Only:** Expose self-describing **OpenAPI 3.1** (`/openapi.json`, `/health`, `/capabilities`), **MCP** (`FastMCP` / `@modelcontextprotocol/sdk`), `--json` CLI output, and standard interchange formats (Markdown + YAML frontmatter, JSON Schema, CSV/TSV).
* **Zero Hardcoded Personal Paths in Core:** Keep personal integrations (local vault paths, `AnkiConnect`, `Paradee TTS`, custom webhooks) inside thin, configurable **adapter modules** driven by user config or `ecosystem-registry.json` so the app can ship cleanly as a standalone product.
