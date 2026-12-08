# Harness Profile: CommandCode (`commandcode`)
Capabilities: `structured_question=false`, `multi_select_question=false`, `inline_html_ui=false`, `slash_commands=[]`, `native_plugins=false`, `sidecar_ui=false`, `skills_discovery=false`, `mcp=false`, `background_daemon_flag=null`.

## Detection Signals
- Global rules file: `~/.commandcode/AGENTS.md`
- Environment / config hints: `AGENT_HARNESS=commandcode` or `~/.commandcode/`
- Native tool hints: none

## Interactive Gate & Visual Previews
- **Decision Gate:** Text-mode NATO agenda via `skills/interactive-gate/references/nato-fallback.md`.
- **Visual Previews:** Save standalone HTML previews to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` when requested.

## Host Quirks, MCP & Plugins
- **Skills Resolution:** Read skills on demand from `%USERPROFILE%\.agent-framework\skills\<name>\SKILL.md`.
- **MCP:** `mcp.format="none"` — omitted from `sync_mcps.py` and `ecosystem_doctor.py` core MCP drift checks.
