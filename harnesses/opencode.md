# Harness Profile: OpenCode (`opencode`)
Capabilities: `structured_question=false`, `multi_select_question=false`, `inline_html_ui=false`, `slash_commands=[]`, `native_plugins=false`, `sidecar_ui=false`, `skills_discovery=true`, `mcp=true`, `background_daemon_flag=null`.

## Detection Signals
- Global rules file: `~/.config/opencode/AGENTS.md`
- Environment / config hints: `AGENT_HARNESS=opencode` or `~/.config/opencode/`
- Native tool hints: none

## Interactive Gate & Visual Previews
- **Decision Gate:** Text-mode NATO agenda via `skills/interactive-gate/references/nato-fallback.md` (unless a host update adds a structured picker).
- **Visual Previews:** Save standalone HTML previews to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` when requested.

## Host Quirks, MCP & Plugins
- **Skills (`skills_only`):** Syncs core skills plus flattened plugin skills into `~/.config/opencode/skills/`.
- **MCP (`opencode_json`):** Config at `~/.config/opencode/opencode.json` under `"mcp"` (`type: "local"|"remote"`, list-form `command`). Syncing preserves user `"enabled": false` overrides and audits/cleans legacy `"mcp.servers.*"` entries.
