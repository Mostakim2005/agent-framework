# Harness Profile: Codex (`codex`)
Capabilities: `structured_question=false`, `multi_select_question=false`, `inline_html_ui=false`, `slash_commands=[]`, `native_plugins=false`, `sidecar_ui=false`, `skills_discovery=true`, `mcp=true`, `background_daemon_flag=null`.

## Detection Signals
- Global rules file: `~/.codex/AGENTS.md`
- Environment / config hints: `AGENT_HARNESS=codex` or `~/.codex/`
- Native tool hints: none

## Interactive Gate & Visual Previews
- **Decision Gate:** Text-mode NATO agenda via `skills/interactive-gate/references/nato-fallback.md`.
- **Visual Previews:** Save standalone HTML previews to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` when requested.

## Host Quirks, MCP & Plugins
- **Skills (`skills_only`):** Syncs core skills plus flattened plugin skills into `~/.codex/skills/`. Note that `~/.codex/skills` may be an NTFS junction/managed dir — always check `LinkType` before recursive cleanup.
- **MCP (`codex_toml`):** Config at `~/.codex/config.toml` using `[mcp_servers.<name>]` TOML sections. Adapter updates matching sections atomically while preserving unrelated TOML keys and comments.
