---
name: power-profiles
description: >-
  Manage and switch Windows CPU power profiles safely without limiting integrated GPU (Vega 7)
  clocks or using unstable manual undervolting. Use when inspecting active CPU clock/boost caps,
  creating or switching between Cool (<4 GHz), Balanced-Cap, 4.2 GHz Performance, and Stock Turbo
  profiles, or tuning PROCFREQMAX / PERFBOOSTMODE via deterministic CLI commands. Do NOT use for Linux/macOS tuning, GPU overclocking, or manual undervolting.
---

# CPU Power Profiles (`power-profiles`)

Deterministic, weak-model-safe Windows `powercfg` manager for switching CPU frequency/boost caps while leaving integrated GPUs (e.g., AMD Radeon Vega 7) uncapped.

## 1. Curated Presets

| Preset Key | Aliases | Windows Scheme Name | AC Max CPU Freq (`PROCFREQMAX`) | Boost Mode (`PERFBOOSTMODE`) | Intended Use |
|---|---|---|---|---|---|
| `cool` | `rag-cool` | `RAG Cool Embedding (<4 GHz)` | `3850` MHz (tunable to `3900`/`4000`) | `Efficient Enabled` (`3`) | Quiet / low-temp daily work & embeddings (<75 C) |
| `balanced-cap` | `rag-balanced` | `RAG Balanced Embedding (<4 GHz)` | `3950` MHz | `Efficient Enabled` (`3`) | Slightly higher daily cap under 4 GHz |
| `perf-4200` | `4.2`, `4200`, `4.2ghz` | `CPU Performance (4.2 GHz)` | `4200` MHz | `Efficient Enabled` (`3`) | Gaming / builds with mild thermal headroom |
| `stock` | `turbo`, `factory`, `balanced` | `Balanced` (`381b4222-...`) | `0` (Unlimited) | `Aggressive` (`2`) | Factory default full Turbo Boost (max single-core) |

*Note:* `SUB_PROCESSOR` (`PROCFREQMAX`, `PERFBOOSTMODE`, `PROCTHROTTLEMAX`) governs **CPU cores only**; it keeps AMD's factory-stable V/F curve intact (not manual undervolting) and does **not** cap the Vega 7 iGPU.

## 2. Standard Commands (Use `--json` When Parsing Output)

Run via the global shim `power-profile` (or directly via Python):

```powershell
# 1. Inspect active scheme, CPU cap (MHz), boost mode, and all available schemes
power-profile status --json
power-profile list

# 2. Create/verify all curated profiles (idempotent; creates "CPU Performance (4.2 GHz)" if absent)
power-profile ensure --json

# 3. Switch profiles in one command (verifies active state afterward)
power-profile switch cool
power-profile switch balanced-cap
power-profile switch perf-4200
power-profile switch stock

# 4. Tune the AC frequency cap (MHz) on the active profile or a specific preset (0 = unlimited)
power-profile set-cap 4000 --target cool --json
power-profile set-cap 3900 --target cool --json

# 5. Tune processor boost mode without changing frequency cap
power-profile set-boost disabled --target cool --json
```

*(Direct Python path: `python "%USERPROFILE%\.agent-templates\skills\power-profiles\scripts\power_profiles.py" ...`)*

## 3. Rules & Edge Cases for Agents
1. **Always inspect first:** Run `power-profile status --json` before modifying plans so you know the user's current active GUID and cap. If the target preset or frequency cap trade-off is unspecified, ask via `skills/interactive-gate/SKILL.md` (`ask_question` with `is_multi_select: true`).
2. **Respect safe MHz bounds:** `set-cap` rejects values between `1` and `1999` MHz unless `--force` is passed (to avoid stalling the system at minimum idle clocks). Use `0` for unlimited.
3. **Never delete built-in schemes:** `Balanced`, `High performance`, and `Power saver` are managed by Windows; `ensure` only creates/updates `CPU Performance (4.2 GHz)` by cloning `Balanced`.
4. **Immediate activation:** `set-cap` and `set-boost` automatically re-apply `powercfg /setactive` if the target scheme is currently active so changes take effect without a reboot.
5. **Verify after switching:** Confirm `verified.ac_max_freq_mhz` and `active_guid` in the `--json` output match the requested preset.
