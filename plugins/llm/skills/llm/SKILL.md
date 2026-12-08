---
name: llm
description: Lightweight LLM model & effort-level comparator powered by Database Manager — queries AA Intelligence Index, cost/task, time/task, token/cache pricing, blended costs, base-model % deltas, and generates interactive Pareto/bar/effort HTML charts. Do NOT use for calling LLM APIs directly (use gemini-api-dev) or editing Database Manager source code.
---

# LLM Model & Effort Advisor (`llm`)

Use this skill when the user wants to compare LLMs, choose the best model/effort tier for a task, check pricing (`input`, `output`, `cache_read`, `cache_write`, blended $/1M), inspect Pareto optimality, refresh live benchmarks, add/override model data, or generate visual charts.

All canonical data, scrapers, SQLite tables, and the reusable HTML visualization shell live in **Database Manager**. Do **not** duplicate scraping or chart code here — always call `scripts/llm_tool.py` (resolved relative to this `SKILL.md`).

## 1. Quick Decision & Comparison Commands

Run `scripts/llm_tool.py` from this skill's directory (or pass its full path):

```powershell
# Compare specific models across all concrete effort levels vs a base model
python scripts/llm_tool.py query --models "hydrogen,neon,carbon,sonnet-5.5,deepseek-v4.1,glm-5.3,hy4,qwen4-max,mimo-v2.6-pro" --base "gemini-4-hydrogen:medium" --sort value --json

# Show only Pareto-optimal variants under $2.50/task
python scripts/llm_tool.py query --pareto --max-cost 2.50 --sort intel

# Custom blended token mix weights (input,output,cache_read,cache_write)
python scripts/llm_tool.py query --models "hydrogen,sonnet-5.5" --weights "0.6,0.25,0.12,0.03" --sort blended
```

## 2. Generate Reusable Interactive Visuals

The visualization shell lives in Database Manager (`web/ai/viewers/model_explorer_shell.html`). Passing `--chart` injects the selected dataset into a standalone offline HTML file in `%USERPROFILE%\Downloads\`:

```powershell
# Chart types: pareto | bar | effort | delta | ratios | tokens
python scripts/llm_tool.py query --models "hydrogen,neon,carbon,sonnet-5.5,deepseek-v4.1,glm-5.3,hy4,qwen4-max,mimo-v2.6-pro" --base "gemini-4-hydrogen:medium" --chart pareto
```

If Database Manager server (`http://127.0.0.1:8770`) is running, the live interactive shell is also at:
`http://127.0.0.1:8770/ai/viewers/model_explorer_shell.html`

On harnesses with `sidecar_ui: true` (e.g., Antigravity — see `harnesses/antigravity.md`), this plugin also ships the **LLM Explorer** auxiliary-pane sidecar (`sidecars/llm_explorer/`). When the user wants to open the visual comparison panel beside the chat, surface `[LLM Explorer](sidecar://llm/llm_explorer/)`.

## 3. Refresh Live Data or Add/Override Models

```powershell
# Pull latest OpenRouter + Models.dev + Artificial Analysis (all effort variants)
python scripts/llm_tool.py refresh

# Add a new model or override an effort variant in Database Manager (persists across refreshes)
python scripts/llm_tool.py upsert --id "vendor/new-model" --name "New Model" --provider "Vendor" --effort high --intel 55.0 --cost-task 1.80 --time-task 450 --in 1.5 --out 6.0 --cache-read 0.15 --cache-write 1.8
```

## 4. Reporting Rules

1. Always cite concrete variant names with effort tier (e.g., `Gemini 4 Neon (Medium)`, not just `Neon`).
2. When comparing models, report **AA Index**, **Cost/Task ($)**, **Time/Task (s)**, **In/Out/Cache Read/Cache Write ($/1M)**, and **% deltas** relative to the chosen baseline.
3. For deeper Database Manager maintenance or schema details, read `Database Manager/docs/modules/ai-runbook.md`.
