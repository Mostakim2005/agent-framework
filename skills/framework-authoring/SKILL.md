---
name: framework-authoring
description: >-
  Use when adding, updating, moving, merging, or splitting skills, universal rules, helper scripts,
  or templates in Agents Framework (.agent-framework); when deciding whether a directive belongs in
  global AGENTS.md, a harness overlay, a skill, a references/ file, a script/test, or project docs;
  when distributing a project-specific skill into a project repo; or when asked to self-diagnose the
  framework for misplaced, duplicated, ambiguous, or mis-sequenced directives. Do NOT use for
  project-specific repo docs (use repo-sync) or harvesting session preferences (use
  context-harvester).
---

# Agents Framework Authoring, Placement & Self-Diagnosis (`framework-authoring`)

Keeps every directive in its right home, stated once, worded so it has one reading, and placed at the step where it is acted on. File size, byte, and line counts are never a criterion here.

## 1. Placement Rubric (Where a Directive Belongs)
| Home | Put it here when | Examples |
| :--- | :--- | :--- |
| Global `AGENTS.md` | It must shape behavior before any skill is chosen, or applies to most tasks in every harness, and can be stated as a principle, invariant, gate, or one-line trigger. It is loaded every turn in all harnesses; harnesses with `skills_discovery: false` only find skills through its Skill Index. | Fit to Context, Universal Question Rule, Step gates, Skill Index lines |
| `harnesses/<id>.md` | It is true for one host only (tool names, daemon flags, MCP formats). | Picker tool binding, background-shell flag |
| `skills/<name>/SKILL.md` | It is a procedure, checklist, or domain workflow needed only for certain tasks. | `repo-sync` modes, `thinking-lenses` |
| `skills/<name>/references/*.md` | Only some branches of the skill need it (domain sheet, prompt template, lookup table). Split by *when it is needed*, never by length. | `uiux-audit` domain guides, `nato-fallback.md` |
| `scripts/` + `tests/` + `ci_validate.py` | A machine can check it deterministically. Enforce it in code, not prose. | Skill Index parity, frontmatter, duplicate directives |
| Project `./AGENTS.md` / `docs/` | It is true for one repo only. | Ports, repo traps |
| Project `.agents/skills/<name>/` | A skill serves one project. Keep the master here and distribute it (Section 5). | `stem-lab-builder` |

## 2. Directive Quality Check (Run on Every New or Edited Directive)
1. **Placement:** Is it in the right home per Section 1?
2. **Duplication:** Is it stated once, with one-line pointers elsewhere? A one-line principle in `AGENTS.md` plus its elaboration in one skill is fine; the same instruction restated in two places is not. `ci_validate.py` warns on duplicate lines.
3. **Wording Hazard:** Could a literal-minded or weaker model misread it, over-apply it, or find it contradicting another rule (e.g., "ask about any decision" vs. "pick safe defaults for two-way doors")? Reword until there is one reading.
4. **Sequencing:** Is it stated at the step where it is acted on, so an agent reading top to bottom meets it at the right moment? Move triggers to the step that executes them.
5. **Functional ROI:** Does it change agent behavior in a way that matters (`thinking-lenses` lens 2)? If not, drop it.

Runtime or upload limits with a technical reason (e.g., the 350 KB Gemini Web attachment cap in `gemini-web`) are functional requirements, not directive budgets, and stay.

## 3. Merge / Split Heuristics
- **Merge** two skills when they share the same trigger, lifecycle moment, and output, or when one is never loaded without the other.
- **Split** a skill when it mixes jobs with different triggers or moments, or when one part is useful on its own (how-to-think `thinking-lenses` vs. how-to-ask `interactive-gate`).
- **Keep separate, sharpen triggers** when skills share a domain but run at different moments (`handover` vs. `context-harvester`, `repo-bootstrap` vs. `repo-sync`): fix collisions with `Do NOT use for ...` clauses.
- **Vendored upstream skills** (e.g., `last30days`): do not restructure; route changes through `upstream-merge`.

## 4. New Skill & Trigger-Quality Checklist
1. `name` in YAML frontmatter MUST match the directory name (`skills/<name>/SKILL.md`).
2. `description` MUST state both:
   - **Positive trigger:** *"Use when..."* (concrete task keywords).
   - **Negative trigger:** *"Do NOT use for..."* (prevents trigger collisions with sibling skills).
3. Register the skill in `sync-manifest.json` under one pack (`core`, `dev-workflow`, `audit`, or `system-ops`).
4. Add a compact 1-line trigger in `AGENTS.md` (`Skill Index`) and update `README.md`.
5. **Baseline-test before finalizing:** Run a realistic failure scenario (or dry prompt) without vs. with the skill, verify trigger keywords match without colliding with sibling skills, and patch any loophole the test exposes.
6. Layout: `skills/<kebab-name>/SKILL.md` + optional `references/`, `scripts/*.py` (Python 3 stdlib), and `tests/test_<name>.py`. If the skill serves one project, also register it under `project_skills` (Section 5).

## 5. Project-Specific Skills (Master Here, Copies in Projects)
- The master copy always lives in `skills/<name>/`; edit only the master.
- Register targets in `sync-manifest.json` -> `project_skills`: `{"<skill>": [{"registry_id": "<ecosystem-registry id>"} or {"path": "<absolute repo path>"}]}`.
- `sync-all.ps1` mirrors each master into `<repo>/.agents/skills/<name>/` (overwriting project-side edits and pruning removed files) and never commits or pushes the target repo.

## 6. Self-Diagnosis Mode
Trigger: "self-diagnose / audit the framework", after adding several rules in one session, or when an agent misfollows a rule.
1. Run `ci_validate.py` and `sync_skill_index.py --check`; collect duplicate-directive warnings.
2. Read `AGENTS.md` top to bottom as a weaker model would; run the Section 2 check on each directive.
3. Inventory skill descriptions; apply Section 3 and look for trigger collisions.
4. Run a `thinking-lenses` full pass on the proposed changes.
5. Present findings via `skills/interactive-gate/SKILL.md`: `Item | Finding (Placement / Duplicate / Wording / Sequencing / ROI) | Action (Keep / Move / Merge / Split / Reword / Resequence / Drop) | Target`.
6. Apply approved changes, then run Section 7.

## 7. Verification Commands (Required Before Committing)
```powershell
# Use py -3 instead of python if python is not on PATH
python scripts/sync_skill_index.py --check
python scripts/ci_validate.py
python -m unittest discover -s tests -p "test_*.py" -v
```

## Ownership Table & Inventory Rules
| Domain | Single Owner |
| :--- | :--- |
| GitNexus & Serena code intelligence | `code-intel` |
| Ecosystem registry, SharedLibraries, ports, `PC Manager/contracts`, initiatives, `projectTypes` | `ecosystem` |
| Docs<->code & doc<->doc sync, `TEMP_SYNC_*.md`, RAG sync | `repo-sync` |
| Session memory, Non-Goals, tombstones, Global `AGENTS.md` sync | `context-harvester` |
| Directive placement, quality, inventory & ownership | `framework-authoring` |

**Inventory Rules:**
- Every skill or plugin (own, vendored, or marketplace) must be recorded in `inventory/skills.json` or `inventory/plugins.json`.
- Third-party skills live in `vendor/skills/` (gitignored unless permissively licensed and <=5 MB); harness-specific skills are either vendored or distilled into existing skills.
- Project-specific skills live in `project-skills/` and are bound by generic `projectTypes` in `inventory/project-types.json` + `ecosystem-registry.json`, never by mutable project names.
