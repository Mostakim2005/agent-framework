---
name: framework-authoring
description: >-
  Use when adding or updating skills, universal rules, helper scripts, or templates inside Agents
  Framework (.agent-framework) without bloating global AGENTS.md. Enforces progressive disclosure
  (SKILL.md <= 6 KB + references/), pack registration, and sync_skill_index.py verification. Do
  NOT use for project-specific repo docs (put those in ./AGENTS.md or docs/).
---

# Agents Framework Authoring & Anti-Bloat SOP (`framework-authoring`)

Keeps global `AGENTS.md` lean (`<14 KB`) while ensuring every new capability is discoverable, tested, and progressively disclosed across all harnesses.

## 1. Where New Capabilities Belong (Zero-Bloat Rule)
- **Never** add multi-step procedures, shell recipes, or reference tables to global `AGENTS.md`.
- **Global `AGENTS.md`:** Strictly hard invariants, triage gates, and 1-line skill triggers in Section 5.
- **New Workflow / Tool:** Create `skills/<kebab-name>/SKILL.md` (`<= 6 KB`) + optional `scripts/*.py` (Python 3 stdlib) + `tests/test_<name>.py`.
- **Large Checklists / Tables (`> 6 KB`):** Move into `skills/<kebab-name>/references/*.md` and link them on demand from `SKILL.md`.

## 2. Frontmatter & Trigger-Quality Checklist
1. `name` in YAML frontmatter MUST match the directory name (`skills/<name>/SKILL.md`).
2. `description` MUST state both:
   - **Positive trigger:** *"Use when..."* (concrete task keywords).
   - **Negative trigger:** *"Do NOT use for..."* (prevents trigger collisions with sibling skills).
3. Register the skill in `sync-manifest.json` under one pack (`core`, `dev-workflow`, `audit`, or `system-ops`).
4. Add a compact 1-line trigger in `AGENTS.md` (`Skill Index`) and update `README.md`.
5. **Baseline-test before finalizing:** Run a realistic failure scenario (or dry prompt) without vs. with the skill, verify trigger keywords match without colliding with sibling skills, and patch any loophole the test exposes.

## 3. Verification Commands (Required Before Committing)
```powershell
python scripts/sync_skill_index.py --check
python scripts/ci_validate.py
python -m unittest discover -s tests -p "test_*.py" -v
```
