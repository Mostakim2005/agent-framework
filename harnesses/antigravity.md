# Harness Profile: Antigravity (`antigravity`)
Capabilities: `structured_question=true`, `multi_select_question=true`, `inline_html_ui=true`, `slash_commands=["/grill-me"]`, `native_plugins=true`, `sidecar_ui=true`, `skills_discovery=true`, `mcp=true`, `background_daemon_flag="IsDaemon=true"`.

## Detection Signals
- Global rules file: `~/.gemini/AGENTS.md`
- Environment / config hints: `AGENT_HARNESS=antigravity`, `ANTIGRAVITY_SESSION` (if set), or `~/.gemini/`
- Native tool hints: `ask_question`, `generative_ui`, `run_command(..., IsDaemon=...)`, `<skills>` prompt block

## Interactive Gate & Visual Previews
- **Decision Gate:** Always invoke `ask_question` with `is_multi_select: true` in the same turn as any `D1`/`D2` table or decision. Never end a decision turn text-only.
- **Grilling:** `/grill-me` is available natively for multi-round architectural alignment.
- **Visual Previews & Diagrams:** Use `generative_ui` (load `skills/interactive-gate/references/generative-ui.md` — `<agent-embed>` for `<= 450px` inline widgets with allowlisted Tailwind URL `https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js` and inlined `%LOCALAPPDATA%\SharedLibraries` assets); use `archify` for system architecture HTML exports to `%USERPROFILE%\Downloads\`.

## Host Quirks, MCP & Plugins
- **Background Shells:** Never pass `IsDaemon=true` on `run_command` for persistent servers — manage long-lived services via `server-manager` or external detached scripts.
- **Skills & Plugins:** Scans `~/.gemini/config/skills`, `~/.gemini/config/plugins`, and `~/.agents/skills`; keep plugin skills out of `~/.agents/skills` to prevent duplicate entries.
- **MCP (`antigravity_json`):** Config at `~/.gemini/config/mcp_config.json` (`serverUrl`, `disabled: false`). `context7` is plugin-provided (`~/.gemini/config/plugins/context7`) — skip duplicating `context7` in `mcp_config.json`. Legacy `~/.gemini/config/skills.json` entries pointing to `~/.agent-templates/skills` are auto-pruned.
- **Sidecar UIs:** Built-in `sidecar://` panels (e.g., `plugins/llm/` Explorer) are supported.
