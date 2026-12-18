---
name: opencode-model-selector
description: >-
  Use when the user asks which OpenCode models actually work right now, wants to test/probe
  every model in their picker with a tiny message, tell free vs paid/limited vs unusable apart,
  hide the unusable or duplicate models from the picker, smart-deduplicate the same model
  offered by several providers, or unhide models after topping up credits or reconnecting a
  paid subscription/API key. Do NOT use for adding/removing provider auth or API keys (use the
  opencode skill + Providers docs), changing the default model only, or pricing research
  (use the Model Manager / llm comparator).
---

# OpenCode Model Selector (`opencode-model-selector`)

Probe every model in the live OpenCode catalog with a minimal message, classify what actually
works today (free / metered-paid / needs-balance / auth-fail / timeout), then hide the rest so
the picker only shows usable models — and restore them when credits or subscriptions return.

## Quick Workflow

```powershell
# 1. Probe all catalog models (resumable; ~1-5s each, slow models hit --timeout)
py -3 scripts/probe_models.py --out ./model-probe-results.jsonl --jobs 4 --timeout 180

# 2. Dry-run the smart keep/hide plan, then apply (backs up config first)
py -3 scripts/dedupe_models.py --results ./model-probe-results.jsonl
py -3 scripts/dedupe_models.py --results ./model-probe-results.jsonl --apply

# 3. Later, after topping up / reconnecting: unhide a group from the saved hidden list
py -3 scripts/restore_models.py --provider openrouter
py -3 scripts/restore_models.py --category auth-fail --dry-run
```

Resolve `scripts/*.py` relative to this `SKILL.md` in other skill roots. Python 3 stdlib only.

## 1. Probe (`scripts/probe_models.py`)

- Inventory comes from the live service: `opencode api get /api/model` (location-scoped:
  run it from the project whose picker you are curating).
- One probe per unique `provider/modelID` (catalog rows that share a modelID, e.g. OpenAI
  `*-fast` variants, are probed once): `opencode run --format json --archived --model <sel> "Reply with exactly: OK"`.
  `--archived` keeps probe sessions out of session lists.
- Classification (precedence matters):
  - `ok-free` / `ok-paid` — exit 0, no error event; max step `cost` > 0 ⇒ paid, else free.
  - `auth-fail` — `provider.auth`, expired/revoked sign-in, HTTP 401, invalid API key.
    Checked **before** balance: a 401 body may also mention credits.
  - `needs-balance` — HTTP 402 / insufficient credits. Note OpenRouter reserves the full
    context window, so a near-empty balance fails large-context models while tiny cheap
    models still succeed — that is real, not a probe bug.
  - `quota-limited` — 429 / quota / usage-limit wording.
  - `timeout` — no response within `--timeout` (some Google models need 240s+; retry slow
    providers with a longer timeout before declaring them dead).
  - `unavailable` / `content-filtered` / `network` / `other-error` — as named.
- Results append to the `--out` JSONL as they finish; rerunning skips already-probed models
  (`--force` reprobes). Raw snippets (last 400 chars) are kept per model for reclassification.

## 2. Smart Dedupe (`scripts/dedupe_models.py`)

Winner selection per model identity (last path segment, `:free`/`:tee`/`-free` stripped —
so `opencode/hy4-flash-free` and `openrouter/tencent/hy4-flash` are the same identity):

1. Working beats broken (`ok-free`/`ok-paid` only are keepable).
2. Free beats paid; then lower probed cost; then non-`:tee`; then direct provider over
   aggregators (OpenRouter / gateways).

Exactly one copy per identity stays visible. Flags: `--keep-free-only`,
`--keep-all-working` (skip dedupe among working), `--keep provider/model` (force-keep,
repeatable). Default is a dry-run plan; `--apply` writes.

## 3. Hide Mechanics & Artifacts

- Hiding = `disabled: true` in `~/.config/opencode/opencode.json` under
  `providers.<id>.models.<key>`, applied to **both** the entry `modelID` and its catalog
  `id` when they differ (OpenAI `*-fast` rows survive a modelID-only disable).
- Config is backed up first (`opencode.json.bak-<date>-modeldedupe`); config reloads live,
  no service restart needed. Post-apply parity check: `opencode models` count == kept count.
- Every apply writes the hidden list next to the config:
  `hidden-models-<date>.json` (machine-readable: provider, id, modelID, config keys,
  category, unhide trigger) + `.md` (grouped human list). Quote these paths to the user.
- Beware inert legacy entries: config keys whose IDs don't match live catalog IDs
  (e.g. dash-slugs vs dotted IDs) hide nothing — dedupe diffs against the backup, and
  restore only touches keys recorded in the hidden list.

## 4. Restore (`scripts/restore_models.py`)

Unhide by `--provider`, `--category` (`needs-balance`, `auth-fail`, `timeout`,
`duplicate`), `--selector`, or `--all`; removes `disabled:true` for the recorded config
keys only (backing up first). Typical triggers: top up OpenRouter credits
(`--provider openrouter`), reconnect ChatGPT sign-in (`--provider openai`), fix a gateway
token (`--provider cloudflare-ai-gateway`). Restoring the config backup undoes everything.

## Classification → Category Map (for the hidden list)

| Probe class | Hidden category | Means |
| :--- | :--- | :--- |
| `needs-balance` | `needs-balance` | Provider reachable, wallet empty |
| `auth-fail` | `auth-fail` | Sign-in expired/revoked or key missing/invalid |
| `timeout` | `timeout` | No response within probe timeout |
| `ok-paid`/`ok-free` but not winner | `duplicate` | Same model kept via a better copy |
| `quota-limited`/`unavailable`/`network`/`other-error` | as-is | See raw snippet in probe JSONL |

## Guardrails

- Probing sends one tiny real request per model: negligible cost, but say so before a full run.
- Never hide the model running the current session without warning (in-flight sessions keep
  their settings, but new sessions lose the default).
- Report results and the keep/hide counts **before** applying; hiding is one config edit and
  reversible, but the user should approve the keep set.
