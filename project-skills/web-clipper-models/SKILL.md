---
name: web-clipper-models
description: >-
  Use when configuring, live-testing, starring, hiding, or reordering AI harnesses, model#effort
  slugs, and ordered fallback chains for Web Clipper Manager via tools/configure-models.js and
  local JSON registries (harnesses.json, models.json) — including adding future harnesses like
  CommandCoder or Freebuff. Do NOT use for general LLM benchmark comparisons (use llm) or editing
  DeepSeek Harness Model Manager pricing (use model-manager).
---

# Web Clipper Models & Harnesses Manager (`web-clipper-models`)

## 1. Canonical Files
- **CLI Tool:** `c:\Users\kazir\Documents\Agentic Harness\Web Clipper Manager\tools\configure-models.js`
- **Registries (outside git, never clobbered by git pulls):**
  - `%USERPROFILE%\.local\share\web-clipper\harnesses.json`
  - `%USERPROFILE%\.local\share\web-clipper\models.json`
- **Reference Guide:** `docs/AI_MODELS_GUIDE.md`

## 2. Test-Before-Add Protocol (Mandatory)
Different harnesses use different model slugs and effort variants (`model#low`, `model#medium`, `model#high`). **Always live-test a candidate slug before adding it to favorites or the fallback chain:**

```powershell
cd "c:\Users\kazir\Documents\Agentic Harness\Web Clipper Manager"

# 1. Inspect current harnesses, favorites, hidden models, and fallback chain
node tools/configure-models.js show

# 2. Live-test a candidate backend + model#effort (useFallback=false; returns latency + reply)
node tools/configure-models.js test cliproxy gemini-4-hydrogen#medium
node tools/configure-models.js test opencode opencode/deepseek-v4.1-flash-free#high

# 3. Only after `test` succeeds, add & star it, then update the ordered fallback chain
node tools/configure-models.js add-model cliproxy gemini-4-hydrogen#medium --fav
node tools/configure-models.js set-chain `
  "cliproxy:gemini-4-hydrogen#medium:medium" `
  "cliproxy:gemini-4-hydrogen#high:high" `
  "cliproxy:gemini-4-neon#low:low" `
  "opencode:opencode/deepseek-v4.1-flash-free#high:high" `
  "opencode:opencode/hy4-flash-free#high:high" `
  "opencode:opencode/muse-ember-1.1-free#high:high"
```

## 3. Adding Future Harnesses (CommandCoder, Freebuff, Custom HTTP/CLI)
```powershell
# OpenAI-compatible HTTP harness
node tools/configure-models.js add-harness freebuff "Freebuff Harness" openai-http "http://127.0.0.1:8320" FREEBUFF_API_KEY

# CLI harness (optional argsTemplate in harnesses.json supports {model}, {effort}, {promptFile})
node tools/configure-models.js add-harness commandcoder "CommandCoder CLI" cli "C:\Users\kazir\.local\bin\commandcoder.exe"
```

## 4. Cleanup & UI Sync
- Star/hide individual models: `fav`, `unfav`, `hide`, `unhide`, `unhide-all`.
- Users can also drag-reorder the fallback chain visually in **Side Panel → Model Popover → `Order ⠿`** or **Options → Section 4: AI Studio → Ordered Fallback Chain**.
- Changes written by `tools/configure-models.js` take effect immediately on the next `aiStatus` / `aiRun` call (no extension reload required).
