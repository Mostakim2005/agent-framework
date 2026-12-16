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

Repo-agnostic protocol for evaluating, selectively porting, and tracking commits from an `upstream` remote (plus any secondary isolated external repos) in any forked repository without blindly merging or overwriting superior local architecture.

## 1. Fetch & Zero-Touch Dry-Run Triage
1. Set `GIT_TERMINAL_PROMPT=0` and fetch `upstream` (`git fetch upstream --prune`).
2. Check for an existing repo ledger (`docs/UPSTREAM_SYNC.md` or `docs/modules/upstream-merge-history.md`) to read the **Last Audited Commit** watermark; otherwise compute `git merge-base HEAD upstream/<branch>`.
3. For small gaps, list commits via `git log --oneline --no-merges <base>..upstream/<branch>`.
4. For large release jumps (50+ commits), run a **zero-touch dry-run merge** before touching the working tree to get exact conflict counts:
   `git merge-tree --write-tree --name-only HEAD upstream/<branch>`
5. Compute the local divergence overlap (`git diff --name-only <merge-base>..HEAD` intersected with upstream's changed files) to separate untouched auto-merges from true collision points.

## 2. Multi-Zone / Secondary Upstream Provenance Audit
If the repository isolates vendored/ported code from secondary external repos (e.g., `_upstream/` zones tracked by `UPSTREAM_PROVENANCE.json` and reference clones in `downloads/`):
1. Fetch each secondary repo's `origin` and compare its pinned provenance commit against `origin/HEAD`.
2. Diff **only the tracked provenance file paths** (`git diff --stat <pinned>..origin/HEAD -- <tracked-files>`) instead of auditing the entire external repo.
3. Port only pure domain/algorithm/prompt fixes into the isolated zone; skip changes tightly coupled to the external app's UI shell or provider plumbing, and update `UPSTREAM_PROVENANCE.json`.

## 3. Head-to-Head Overlap Evaluation (3-Way Decision Matrix)
Inspect actual diffs (`git show --stat` and conflict hunks) — never judge by commit title alone. For every feature where upstream overlaps with a local custom implementation, explicitly choose one of three verdicts:

| Verdict | When to Choose | Example |
| :--- | :--- | :--- |
| **Keep Mine** | Local implementation is hardened, platform-specific, or higher quality; or upstream file is org-specific (signing keys, `AGENTS.md`, canonical `docs/`, `CODEOWNERS`, PR-bot workflows). | Local Ed25519 signing key; local Windows path/loopback hooks; canonical fork `docs/`. |
| **Replace with Upstream** | Upstream closed the gap cleanly with equal or better invariants, eliminating fork maintenance debt. | Upstream model reasoning-effort fix superseding a local workaround. |
| **Keep Both (Additive / Toggleable)** | Both sides add complementary value and can coexist cleanly without conflict. | Upstream dynamic model discovery with local static catalog as fallback; side-by-side settings tabs or feature toggles. |

## 4. Four-Tier ROI Classification
Present findings in four tiers before editing code:
- **Safe / High-ROI:** Security/bug fixes, non-overlapping improvements, genuine capability gaps with low blast radius.
- **Modify / Adapt:** Overlapping features requiring manual conflict resolution, slicing, or compatibility repairs.
- **Skip / Keep Local:** Upstream branding, org governance, signing keys, docs-site overwrites, or weaker competing subsystems.
- **Already Ported:** Commits already cherry-picked or superseded by local work.

## 5. Release-Train Intake & Verification Guardrails
1. Always merge on a disposable `sync/vX.Y.Z` branch (`git merge --no-commit --no-ff <tag>`); never `git checkout --theirs` wholesale and never push to `upstream`.
2. **Protect fork boundaries:** Immediately revert local signing keys, project `AGENTS.md`, canonical `docs/`, and drop upstream-only org/PR-bot workflows.
3. **Structured merges for non-code files:** Perform recursive key-level JSON deep merges for locale catalogs (and sync fork keys into any newly added strict locales); use the repo's package manager (`npm install`, etc.) for lockfiles; regenerate derived API/protocol contracts.
4. **Verify before fast-forwarding `main`:** Run full syntax, unit, contract, architecture, lint, i18n, and hygiene gates on `sync/vX.Y.Z`, fixing any compatibility regressions before fast-forwarding `main`.

## 6. Update the Upstream Sync Ledger
After every triage or merge, update `docs/UPSTREAM_SYNC.md` (or the repo's merge history doc) in plain Markdown (no line numbers, use `file :: symbol` anchors):
- Record primary upstream watermark + release tag, every overlap verdict (`Keep Mine` / `Replace` / `Keep Both`), and every secondary Zone 3 provenance repo (`ported`, `modified`, `skipped`, `no-change`) with rationale.
