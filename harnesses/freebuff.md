# Harness Profile: Freebuff (`freebuff`)
Capabilities: `structured_question=false`, `multi_select_question=false`, `inline_html_ui=false`, `slash_commands=[]`, `native_plugins=false`, `sidecar_ui=false`, `skills_discovery=false`, `mcp=false`, `background_daemon_flag=null`.

## Detection Signals
- Global rules file: `~/.AGENTS.md` (directly in `%USERPROFILE%` root)
- Environment / config hints: `AGENT_HARNESS=freebuff` or `~/.AGENTS.md`
- Native tool hints: none

## Interactive Gate & Visual Previews
- **Decision Gate:** Text-mode NATO agenda via `skills/interactive-gate/references/nato-fallback.md`.
- **Visual Previews:** Save standalone HTML previews to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` when requested.

## Host Quirks, MCP & Plugins
- **Home-Root Layout:** Freebuff stores `.AGENTS.md` directly in `%USERPROFILE%` without a dedicated subfolder — never create extra sibling marker files or folders in `%USERPROFILE%` for Freebuff.
- **Skills & MCP:** Read skills on demand from `%USERPROFILE%\.agent-framework\skills\<name>\SKILL.md`; `mcp.format="none"`.
