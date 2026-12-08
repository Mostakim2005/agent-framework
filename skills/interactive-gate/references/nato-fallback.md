# Text-Mode Interactive Gate (Single-Pass Merged NATO Agenda)

Load this reference when the active harness has `structured_question: false` (or its structured picker tool is unavailable), and automatically use the **Single-Pass Merged NATO Agenda**:

- Put each topic's concise **Findings & Plan** (including the Markdown Pros/Cons/Hybrid comparison table when relevant) directly inside its own NATO block — never split a separate report above a second questions block.
- **Voice-Safe NATO Labels:** `ALPHA`, `BRAVO`, `CHARLIE`, `DELTA`, `ECHO`, `FOXTROT` (always `BRAVO`, never `Beta`), with continuous numbering inside each topic (`Bravo 1`, `Bravo 2`, `Bravo 3`, `Bravo 4`).
- **Explicit Question Tags:**
  - `[Pick One]` — strictly Mutually Exclusive / Either/Or (choosing one invalidates the others; auto-hide Hybrid when incompatible)
  - `[Multiple]` — Mutually Inclusive / multi-select / cherry-pick any combination
  - `[Yes / No]` — binary do/don't
  - `[Confirm]` — straightforward topic with no open choices
- **Free-Text Reminder:** Include a 1-line footer: *"(You can reply with tags like `Alpha 1, Bravo 2 3`, add custom notes to any pick, or type your own direction instead.)"*
- **Visual Preview Fallback (Strictly When Requested):** Save a self-contained HTML/CSS/JS preview directly to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` (preserving exact upstream fork casing; never leave stale preview HTML inside the repo or `docs/`), Mermaid for logic flows, or a Before -> After table for file ops.

```markdown
**ALPHA — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English context + Markdown Pros/Cons table if comparing options.]
* **`[Pick One]` — [Mutually Exclusive — choosing one rules out the others:]**
  * **Alpha 1 *(recommended)*:** [Option] — [What this means in practice.]
  * **Alpha 2:** [Option] — [What this means in practice.]

**BRAVO — [Short Topic Name]**
* **Findings & Plan:** [Concise plain-English context.]
* **`[Multiple]` — [Mutually Inclusive — pick any compatible combination (or add custom text):]**
  * **Bravo 1 *(recommended)*:** [Option] — [Simple explanation.]
  * **Bravo 2:** [Option] — [Simple explanation.]
```
