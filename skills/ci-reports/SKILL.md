---
name: ci-reports
description: >-
  Use when a GitHub Actions CI run fails, when downloading CI failure artifacts via gh run
  download, or when writing a disposable audit, investigation, or standalone preview HTML to
  %USERPROFILE%\Downloads\. Manages patch-ready 5-part CI/audit failure reports without
  polluting git repos. Do NOT use for durable repo docs (use repo-sync or ops-kit).
---

# CI Failure & Disposable `Downloads\` Reports Skill (`ci-reports`)

Keeps repositories clean by routing all disposable reports and previews to `%USERPROFILE%\Downloads\` and formatting CI failure reports so they are immediately actionable.

## 1. Naming & Location Rules (Never Commit to Repo)
- Write every disposable report directly to:
  `%USERPROFILE%\Downloads\<Repo Title Case> - <Short Practical Topic>.md`
- Write standalone preview HTML directly to:
  `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html`
- Preserve exact upstream casing for forks (e.g., `DeepTutor`, `GaussBoard`).
- Never leave CI reports, audit reports, `.ci-logs/`, `.ci-report/`, or preview HTML inside a repository or `docs/`.

## 2. Downloading Failed GitHub Actions Reports
When a GitHub Actions run fails:
1. Check the run ID with `gh run list --limit 5` or `gh run watch`.
2. Download the failure report artifact flattened directly into `Downloads\`:
   ```powershell
   gh run download <run-id> -p "ci-failure-report*" -D "$env:USERPROFILE\Downloads"
   ```
3. Report the saved path in `Downloads\` and summarize the root cause and fix.

## 3. Patch-Ready 5-Part CI / Audit Report Format
When authoring a CI failure report or formal audit report in `Downloads\`, include:
1. **Context:** Repository, branch, commit SHA, and CI run URL (if applicable).
2. **Failure / Coverage Ledger:** Which stages or checks failed vs. passed.
3. **Symbol Anchors:** Exact `path/to/file.ext :: symbolName` anchors for affected code/tests.
4. **Evidence:** Failing command/error logs, root cause, or triggering `git diff` excerpt.
5. **Fix Plan:** Concrete fix sequence or `.patch` specification.
