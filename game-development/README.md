# Game Development Skills (Project-Scoped Master Copy)

This folder holds the **canonical master copy** of all game-development-specific skills (starting with `skills/game-optimize/`).

## Why These Live in `game-development/` (Not `skills/`)
* `sync-all.ps1` syncs every directory under `.agent-framework/skills/` into all global harness skill roots (`~/.gemini/config/skills/`, `~/.config/opencode/skills/`, etc.).
* Game-development skills are **project-scoped** — keeping them here prevents them from consuming context tokens or diluting model attention in non-game chats.
* When you open the **Game Development** workspace (`c:\Users\kazir\Documents\Agentic Harness\Game Development`), its `.agents/skills/` folder mirrors these skills so Antigravity and other harnesses auto-discover them only inside that project.

## Authoring & Sync Workflow
1. Always edit or add game-related skills **here first** (`%USERPROFILE%\.agent-framework\game-development\skills\<skill-name>\`).
2. Mirror updates into the `Game Development` workspace:
   ```powershell
   robocopy "$env:USERPROFILE\.agent-framework\game-development\skills" "c:\Users\kazir\Documents\Agentic Harness\Game Development\.agents\skills" /MIR /NFL /NDL /NJH /NJS
   ```
3. Run `py scripts/validate-repo.py` inside `Game Development` and `py scripts/ci_validate.py` inside `.agent-framework`.

## Included Skills
* `skills/game-optimize/` — Floor-upward game optimization framework (`Intel UHD -> Ryzen Vega 7 -> 6-8 GB dGPU`) with selectable genre modules (`M1`–`M7`), AI-3D/Mixamo/ORM asset pipeline hygiene, engine appendices (`Godot 4.8`, `Three.js`/`Babylon.js`/`Phaser`/`PixiJS`, `Lua/LÖVE/Defold`), and Step 0 profiling/audit checklists.
