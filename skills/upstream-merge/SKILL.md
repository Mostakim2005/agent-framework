---
name: upstream-merge
description: >-
  Use when checking an upstream remote for new commits in any forked repository, triaging which
  upstream commits to port, adapt, or skip, comparing local custom implementations against upstream
  changes for ROI, or updating a repo's upstream sync ledger (docs/UPSTREAM_SYNC.md). Do NOT use for
  routine single-branch git commits, PR code reviews (use code-review-rigor), or local doc-drift
  checks (use repo-sync).
---

# Upstream Merge & Selective ROI Triage (`upstream-merge`)

Repo-agnostic protocol for evaluating, selectively porting, and tracking commits from an `upstream` remote in any forked repository (desktop, web, mobile, Python, Node, etc.) without blindly merging or overwriting superior local architecture.

## 1. Fetch & Baseline Discovery
1. Set `GIT_TERMINAL_PROMPT=0` and fetch the upstream remote (`git fetch upstream`).
2. Check for an existing repo ledger (`docs/UPSTREAM_SYNC.md`) to read the **Last Audited Commit** watermark.
   - If a ledger exists, list only commits since that watermark:
     `git log --oneline --no-merges <last-audited-hash>..upstream/<branch>`
   - If no ledger exists, find `git merge-base HEAD upstream/<branch>` and list commits from there.
3. Never start from `git merge upstream/<branch>` on a diverged fork.

## 2. Divergence & Overlap Scan
1. Compute the local divergence set: `git diff --name-only <merge-base>..HEAD`.
2. For each new upstream commit, count total files touched and how many overlap with local divergence.
3. Search local `git log` for previously cherry-picked, hardened, or independently implemented equivalents so already-covered commits are immediately marked `already-ported`.

## 3. Head-to-Head Local vs. Upstream Evaluation
Inspect actual commit diffs (`git show --stat` and targeted file diffs) and compare them against the local codebase — never judge by commit title alone.

Ask three questions for every non-trivial commit:
- **Does local already have this?** If yes, compare quality, invariants, and integration depth. **Never replace a superior or hardened local implementation with a weaker upstream one.**
- **Is the ROI real?** Does it fix a genuine bug/security issue, close a real capability gap, or noticeably improve performance/UX? Do not merge for the sake of staying "up to date."
- **Can it be sliced?** If an upstream commit mixes a high-value improvement with unrelated bloat (e.g., upstream branding, campaigns, competing subsystems), isolate only the valuable slice.

## 4. Four-Tier ROI Classification
Present findings in four explicit tiers before editing code:

| Tier | Criteria | Action |
| :--- | :--- | :--- |
| **High-ROI Safe / Selective Port** | Security/dependency bumps, isolated bug fixes, genuine capability gaps with low blast radius. | Port cleanly (use the repo's package manager for dep bumps instead of raw lockfile cherry-picks). |
| **Medium / Situational ROI** | Useful features requiring adaptation or slicing to fit local architecture. | Port only the approved slice; explicitly state what sub-part is dropped. |
| **Skip** | Upstream branding, store badges, campaigns, release-version-only bumps, low-ROI churn, or features where local is already better. | Do NOT merge; record as `skipped` with rationale. |
| **Already Ported** | Commits already cherry-picked or superseded by custom local work. | Do NOT re-merge; record as `already-ported`. |

## 5. Selective Implementation Rules
1. Run codebase impact analysis (e.g., GitNexus `impact`) before modifying shared core symbols.
2. Port in order of lowest risk to highest risk, preserving all local invariants (architecture boundaries, tests, i18n parity, security/validation, platform conventions).
3. Strip upstream-specific branding, store metadata, and unrelated release notes.
4. Run the repository's full test, lint, i18n, and smoke suites after porting.
5. After porting new or modified files, refresh the repository's GitNexus/Serena code map (`node .gitnexus/run.cjs analyze --index-only` or `gitnexus analyze`) and doc-graph (`docs_update.py --phase post` if present).

## 6. Update the Upstream Sync Ledger (`docs/UPSTREAM_SYNC.md`)
After every triage or selective port, create or update `docs/UPSTREAM_SYNC.md` in plain Markdown (no line numbers):
- **Header:** Upstream remote URL + branch, Merge Base, and **Last Audited Commit** (`<short-hash>` + upstream tag/date).
- **Commit Table:** Record every evaluated commit with:
  `| Hash | Upstream Subject | Verdict | Rationale |`
  where `Verdict` is one of `ported`, `modified`, `skipped`, or `already-ported`.
- Future runs start directly from the recorded **Last Audited Commit**, avoiding re-auditing historical commits.
