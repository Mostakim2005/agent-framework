# Universal Workflow & Template Reference (`WORKFLOW_REF.md`)
> **1-Line Summary:** On-demand progressive-disclosure reference paired with `AGENTS.md` — slice only the section you need via `grep -n "^## " "%USERPROFILE%\.agent-templates\WORKFLOW_REF.md"`.

## 1. Adaptive Interactive Gate & Visual Preview Templates
*(In skill-capable harnesses with native tools like `ask_question` + `generative_ui`, load `skills/interactive-gate/SKILL.md`. In text-only harnesses, use this fallback: include a plain-English Markdown `Option | Pros | Cons | Hybrid / Notes` table before multi-option decisions, auto-hide Hybrid on strict Either/Or `[Pick One]` choices, and remind the user they can combine picks with custom text or reply with their own direction.)*

### Required Path B Fallback Template (Single Merged Agenda — No Separate Report Above)
Put each topic's concise **Findings & Plan** directly inside its own NATO block (`ALPHA`, `BRAVO`, `CHARLIE`, `DELTA`, `ECHO`, `FOXTROT` — always `BRAVO`, never `Beta`), followed immediately by its decision prompt (`[Pick One]`, `[Multiple]`, `[Yes / No]`, or `[Confirm]`):

```markdown
**ALPHA — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English intent, findings, or proposed changes for this topic.]
* **`[Yes / No]` — Alpha:** [Clear do/don't question in simple English?]

**BRAVO — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English intent, findings, or proposed changes for this topic.]
* **`[Pick One]` — [Single-choice question in simple English?]**
  * **Bravo 1 *(recommended)*:** [Option name] — [What this means in practice.]
  * **Bravo 2:** [Option name] — [What this means in practice.]
* **`[Multiple]` — [Multi-choice optional extras?]**
  * **Bravo 3:** [Option name] — [Simple explanation.]
  * **Bravo 4:** [Option name] — [Simple explanation.]

**CHARLIE — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English summary of a straightforward item with no open choices.]
* **`[Confirm]` — Charlie:** [Short reconfirmation prompt?]
```

### Path C: On-Demand Visual Previews (Strictly When Requested)
- **UI/UX or Visual Changes:** Save a self-contained HTML/CSS/JS preview directly to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` (preserving upstream fork casing; never leave preview HTML in repos or `docs/`).
- **Logic/Flow Changes:** Obsidian- & GitHub-compatible Mermaid flowchart with `classDef` colors, a **Legend** subgraph, labeled directional arrows (`start -> end`), and plain-English walkthrough.
- **File/System Operations:** Before -> After Action Table (`Target | Action | Outcome`).

## 2. Connected 3-Doc Graph & Dynamic Slicing Standard

- **Search-First Dynamic Slicing (Zero Stored Line Numbers):** Never bulk-read `docs/` on startup, never create `INDEX.md`, and never store line numbers in `docs/`. Every doc item uses:
  - `### [TYPE: Descriptive-Slug] | Aliases: synonym 1, synonym 2` (valid `TYPE`: `FEATURE`, `WISHLIST`, `SUBSYSTEM`, `FLOW`, `DECISION`, `TRAP`)
  - Immediately on the next line: `> **1-Line Summary:** ...`
  - Locate live line bounds on the fly with `grep -n -A 1 "^### \[" docs/` (or PowerShell `Select-String`) and read only the matched slice.
- **Unified Symbol Anchors (`::`):** Always use `` `path/to/file.ext :: symbolName` `` across docs, audits, and reports (stay backward-tolerant when reading legacy `->` anchors).
- **Intent -> Bridge -> Execution Roles (`docs/` — Strictly Markdown-Native, Zero HTML):**
  - `docs/PRODUCT.md` (**Intention — What & Why, Invariant**): Vision, UX feel, active features, `[WISHLIST]`, `* **Links:** \`[FLOW: ...]\`, \`[TRAP: ...]\``, and `* **Verified By:**` test anchor or CLI smoke command.
  - `docs/DECISIONS_AND_TRAPS.md` (**Bridge — Turning Intent into Architecture**): Architectural pivots, rejected execution methods, intentional waivers (`[DECIDED BY: HUMAN]` vs. `[DECIDED BY: AGENT]`), and `[TRAP]` landmines with `Protected Code Anchors`. Never log trivial syntax fixes.
  - `docs/ARCHITECTURE.md` (**Execution Method — How, Replaceable**): Canonical owner of implementation `Code Anchors`, system map, tech stack rationale, in-place Mermaid flowcharts (`SUBSYSTEM` / `FLOW`), and extension recipes.
- **Project Root `AGENTS.md` Boundary:** Repo-specific facts only (project name, verification mode, commands, runtime/ports, layout, and 1-line `[TRAP: Slug]` pointers). Never duplicate master `AGENTS.md`.

## 3. Repo Naming, Licensing, Shared Libraries & Ecosystem Registry

- **Naming & Hygiene:** GitHub repos use `kebab-case` (`music-manager`); local folders use `Title Case` with spaces (`Music Manager`); upstream forks preserve exact upstream casing (`DeepTutor`, `GaussBoard`). Keep source modular with strict `.gitignore`; treat `git archive` snapshots as strictly one-time actions.
- **Licensing:** Keep `LICENSE` for **PolyForm Noncommercial 1.0.0** (preserve upstream license on forks) and maintain `THIRD_PARTY_NOTICES.md` split into *"Ships inside the app"* and *"Build / test only — not shipped"* with upstream license links.
- **Shared Assets vs. OS-Default Tools:** Keep CLI/runtime tools in OS-default paths (`PATH`, `%USERPROFILE%\.local\bin`, `site-packages`, system SDKs). Store non-auto-discoverable offline JS/WASM assets (`katex`, `tesseract`, `mermaid`, `pdfjs`, `3dmol`) once in `%LOCALAPPDATA%\SharedLibraries` (`LOCAL_COMMON_LIBRARIES`) and resolve local apps/ports/toolchains from `%USERPROFILE%\.local\share\ecosystem-registry.json` (`LOCAL_ECOSYSTEM_REGISTRY`), writing JSON as **UTF-8 without BOM**.

## 4. Patch-Ready `Downloads\` Reports & Post-Change Report Template

### Disposable Reports (`Downloads\` Only)
Write every one-time/disposable report directly to **`%USERPROFILE%\Downloads\<Repo Title Case> - <Short Practical Topic>.md`** (preserving upstream fork casing; never leave disposable reports in the repo). Every report must be git-patch-ready:
1. Repository, branch, commit SHA, and CI run URL
2. Coverage or Stage Failure Ledger
3. Exact `path/to/file.ext :: symbolName` anchors
4. Failing command/error logs, root cause, or triggering `git diff` excerpt
5. Concrete fix sequence or `.patch` specification

### Required Post-Change Report Template
```markdown
**Done — [Short Task Title]** (`<commit-hash>` pushed to `<branch>` | <checks passed or CI report saved>)
* **[Topic 1]:** [What changed in plain English.] *Why:* [Brief rationale.]
* **[Topic 2]:** [What changed in plain English.] *Why:* [Brief rationale.]
* **Docs updated:** [1-line note on which `docs/` files were updated, or "None (checked — no doc impact)".]
```

## 5. Preference Routing & Master Harness Sync Commands

- **On-Demand Sync (Never Run Watchers/Daemons):**
  - Sync all 7 harnesses (`SymbolicLink -> HardLink -> copy`), all 5 skill junction roots, and GitHub:
    `powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.agent-templates\sync-all.ps1"` (or `run-sync.bat`)
  - Extract Section 8 preferences into `SECTION8_REVIEW.md`:
    `powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.agent-templates\sync-all.ps1" -Extract` (or `run-extract.bat`)
- **Semantic Scope Routing:**
  - **Project-Specific:** Local `./AGENTS.md` or `docs/DECISIONS_AND_TRAPS.md`.
  - **Universal:** Append to master `AGENTS.md` Section 8 as `- [PREF: Descriptive-Slug | YYYY-MM-DD | Category] Plain-English rule.`, then run `sync-all.ps1`.
  - **Ambiguous / Borderline:** Record in `./AGENTS.md` first, then ask in 1 line: *"Recorded in project AGENTS.md. Promote to global master AGENTS.md?"*
