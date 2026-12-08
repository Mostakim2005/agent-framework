# Harness Profile: <DisplayName> (`<id>`)
Capabilities: `structured_question=<true|false>`, `inline_html_ui=<true|false>`, `mcp=<true|false>`, `skills_discovery=<true|false>`, `native_plugins=<true|false>`.

## Detection Signals
- Global rules file: `~/<agents_target>`
- Environment / config hints: `<env_var>` / `~/<config_dir>`
- Native tool hints: `<tool_names_or_none>`

## Interactive Gate & Visual Previews
- Map `skills/interactive-gate/SKILL.md` to this host's structured picker (or `skills/interactive-gate/references/nato-fallback.md` when `structured_question=false`).
- Map visual previews to inline HTML (`inline_html_ui=true`) or standalone `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html`.

## Host Quirks, MCP & Plugins
- Document host-specific daemon flags, MCP config path/format, plugin/skill loading rules, and protected runtime directories.
