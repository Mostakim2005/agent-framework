# Rationale & Findings — OpenCode Model Selector

Why this skill exists, what we learned probing the live catalog on 2026-12-18, and why the
dedupe/hide rules are shaped the way they are. Read this before changing the classification
precedence, dedupe ranking, or hide mechanics in `scripts/`.

## The problem: the catalog lies (politely)

The OpenCode picker lists every enabled model whose provider is *available* — it does not
promise the call will succeed. On 2026-12-18 this machine's catalog showed **123 entries;
only 10 actually answered a one-word probe**:

| Provider | Catalog | Free OK | Paid OK | Needs balance | Auth-fail | Timeout |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| opencode | 4 | 4 | 0 | 0 | 0 | 0 |
| openrouter | 66 | 1 | 4 | 61 | 0 | 0 |
| google | 3 | 0 | 1 | 0 | 0 | 2 |
| openai | 16 | 0 | 0 | 0 | 16 | 0 |
| cloudflare-ai-gateway | 29 | 0 | 0 | 16 | 13 | 0 |
| cloudflare-workers-ai | 4 | 0 | 0 | 0 | 4 | 0 |
| deepseek | 1 | 0 | 0 | 0 | 1 | 0 |

Rejected assumptions (tombstones for future sessions):

- **"Provider connected ⇒ models usable."** False three ways: the stored ChatGPT sign-in had
  expired/revoked (all 16 OpenAI rows fail auth, yet stay in the catalog), Cloudflare Gateway
  authorized *some* upstreams and not others (mixed 402/401 per model family), and Groq/SubQ
  keys existed in the shell env but not in the running Desktop service's env, so they
  contributed zero catalog models. `opencode auth list` reflects the CLI's env + stored
  credentials, not necessarily the service's view.
- **"Catalog `enabled`/status flags mean callable."** Every probed failure above was
  `enabled: true, status: active` in `/api/model`.
- **"Insufficient balance is binary per provider."** OpenRouter reserves the full context
  window up front: the observed 402 said the request needed 256,000 tokens but the balance
  afforded 198,550. Four tiny cheap models passed on the same near-empty balance. Classification
  must therefore be per-model with a real probe, not per-provider from a balance lookup.

## Why probe empirically, and how "free" is proven

Docs/pricing pages go stale and entitlements are account-scoped, so the probe sends
`Reply with exactly: OK` via `opencode run --format json --archived` and trusts the wire:

- **Free vs paid** comes from the step's own `cost` field (free ⇒ exactly 0), not from
  `:free` suffixes or catalog price guesses.
- **Auth before balance** in classification precedence: a 401 body ("Authentication Fails")
  may also contain credit wording; the actionable fix differs (reconnect vs top up).
- **Timeouts are probed twice at a longer limit** before being declared dead: Google's
  `gemini-4-hydrogen` answered in 56s (paid), while `neon`/`carbon` stayed silent past 240s
  twice. A single 90s cut-off would have misreported hydrogen.

## Dedupe rules and their evidence

Same model offered by several providers is the main picker clutter (e.g. `gpt-6.1-sol` via
OpenAI, OpenRouter, and Cloudflare Gateway). Identity = last modelID segment with
`:free`/`:tee`/`-free` stripped. Ranking, with the 2026-12-18 evidence behind each step:

1. **Working only** — broken copies never win over a working one.
2. **Free beats paid** — `opencode/hy4-flash-free` ($0) over `openrouter/tencent/hy4-flash` ($0.0008).
3. **Cheaper beats pricier** — `qwen4-35b-a3b` ($0.00063) over its `:tee` copy ($0.00092);
   `:tee` also carries a routing constraint for no benefit here.
4. **Direct beats aggregator** — aggregator failures were per-upstream and opaque (Cloudflare
   Gateway mixed 402/401 by model family); a direct provider fails in one place.

Result for 2026-12-18: keep 8 (5 free + `openrouter/qwen/qwen4-35b-a3b`,
`openrouter/upstage/solar-mini-4-5`, `google/gemini-4-hydrogen`), hide 115 entries.

## Hide mechanics traps (learned the hard way)

- **Disable by both keys.** Catalog rows have distinct `id`s but shared `modelID`s for
  variants (OpenAI `gpt-6.3-astra` vs `gpt-6.3-astra-fast`). `disabled:true` on the modelID
  alone left all 8 `-fast` rows visible; the `id` keys had to be disabled too.
- **Stale config keys hide nothing.** The pre-existing config held 372 `disabled:true`
  entries with dash-slug IDs (`deepseek-v4-pro`) that match no live catalog ID
  (`deepseek-v4.1-flash-1017`). Always verify with `opencode models` count after applying.
- **Config reloads live** — no service restart after editing `opencode.json`; the picker and
  `/api/model` reflect hides immediately. A backup (`opencode.json.bak-<date>-modeldedupe`)
  plus the hidden-list files are the restore contract; `restore_models.py` only touches keys
  recorded in the hidden list, so inert legacy entries are never disturbed.

## Alternatives rejected

- **Toggling models in the Desktop picker UI**: not scriptable, not auditable, no restore list.
- **Deleting unusable providers from config**: destroys the one-step restore path when a
  subscription is renewed; hiding with a recorded reason is strictly better.
- **Probing in parallel without per-model timeouts**: two silent Google models would stall a
  sequential 123-model run for 8+ minutes; `--jobs` + `--timeout` bounds the worst case.

## Re-running later (after top-up / reconnect)

1. `probe_models.py` again (resumable; `--force` for a fresh verdict).
2. `restore_models.py --provider <funded-provider>` to unhide that group, or
   `dedupe_models.py --apply` from fresh results to re-derive the whole keep set.
3. Verify: `opencode models` count matches the intended keep set; smoke one restored model.
