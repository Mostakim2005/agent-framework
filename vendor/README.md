# Vendored Third-Party Skills (`vendor/`)

This folder holds local master copies of third-party skills used across harnesses.

- `vendor/skills/<name>/`: Active third-party skills synced into `~/.agents/skills/` by `sync-all.ps1`.
- `vendor/intake/opencode/`: Raw intake copies of OpenCode-only skills kept locally for reference and distillation (not synced, gitignored).

## Public Repo Licensing Policy

Because `Mostakim2005/agent-framework` is a **public** repository:
- Only vendored skills with a verified permissive `LICENSE` file and modest size (e.g., `humanizer`) are tracked in Git.
- Unlicensed or oversized (>5 MB, e.g., `archify`) vendored skills are listed in `.gitignore` and tracked via `inventory/skills.json` (`source_url`, `ref`, `license`) so they can be re-fetched on a new machine without redistributing unlicensed or bloated assets.
