# LLM Plugin (Agents Framework)

Lightweight cross-harness plugin (`llm`) for comparing LLMs across real effort levels (`low`, `medium`, `high`, `xhigh`, `max`, `non-reasoning`, `default`), token & cache pricing (`input`, `output`, `cache_read`, `cache_write`, blended $/1M), task time, speed, base-model `%` deltas, and Pareto frontiers.

All scraping, storage, SQLite compilation, and the reusable interactive HTML/Chart.js shell live in **Database Manager** (`src/scrapers/multi_site_ai.py`, `src/ai_explorer.py`, `web/ai/viewers/model_explorer_shell.html`). This plugin wraps them with:
- **Sidecar UI (`sidecars/llm_explorer/`):** Appears in Antigravity's `... -> Plugins` menu as **LLM Explorer** and renders Database Manager's live shell directly inside the side pane.
- **Skill & CLI (`skills/llm/`):** Lets any harness query, filter, compare, refresh, and export snapshots.

## Quick Commands

```powershell
# Compare models across effort levels against Gemini 4 Hydrogen (Medium)
python scripts/llm_tool.py query --models "hydrogen,neon,carbon,sonnet-5.5,deepseek-v4.1,glm-5.3,hy4,qwen4-max,mimo-v2.6-pro" --base "gemini-4-hydrogen:medium" --sort value

# Generate a standalone interactive Pareto / bar / delta HTML chart in Downloads
python scripts/llm_tool.py query --models "hydrogen,neon,sonnet-5.5" --chart pareto --render-html "$env:USERPROFILE\Downloads\llm-explorer.html"

# Refresh live Artificial Analysis + OpenRouter + Models.dev data
python scripts/llm_tool.py refresh

# Add or override a model/effort variant persistently
python scripts/llm_tool.py upsert --id "vendor/my-model" --name "My Model" --provider "Vendor" --effort high --intel 52.0 --cost-task 1.40 --time-task 420 --in 1.0 --out 5.0 --cache-read 0.1 --cache-write 1.25
```
