---
name: code-review-rigor
description: >-
  Use when requesting a code review on completed changes/PRs OR when receiving review feedback before
  implementing suggestions. Enforces diff-scoped reviewer isolation, technical verification over
  performative agreement, and YAGNI checks. Do NOT use for full-repo audits (use code-audit) or
  UI/accessibility critiques (use uiux-audit).
---

# Code Review Rigor (`code-review-rigor`)

Keeps code reviews objective and technically grounded in both directions—requesting reviews and acting on review feedback.

## 1. Requesting a Review (Diff-Scoped)
1. **When:** After completing a feature/bugfix, touching shared/public APIs, or before merging.
2. **Scope cleanly:** Provide `git diff` / commit range (`BASE_SHA..HEAD_SHA`), stated intent (`docs/PRODUCT.md` or task spec), and test results—never dump noisy session history onto a reviewer subagent.
3. **Triage findings:** Fix **Critical** issues immediately; fix **Important** issues before proceeding; log **Minor** observations only if relevant.

## 2. Receiving Review Feedback (Verify Before Implementing)
1. **Never agree performatively:** Skip *"You're absolutely right!"* or blind compliance. Restate the technical claim or test it directly against the codebase.
2. **Verify every suggestion against live code:**
   - Check actual callers, constraints, and `docs/DECISIONS_AND_TRAPS.md` before changing anything.
   - Check YAGNI: if a reviewer asks for unused generalization or speculative fallbacks, push back with evidence (`grep` / GitNexus `impact`).
3. **Clarify before guessing:** If 1 of 4 review comments is ambiguous, ask about the unclear item before implementing partial fixes.
4. **Push back with evidence when wrong:** Cite the test, line behavior, or requirement that conflicts with the suggestion; implement fixes one item at a time and re-test each change.
