# Harness Profile: Antigravity (`antigravity`)
Capabilities: `structured_question=true`, `multi_select_question=true`, `inline_html_ui=true`, `slash_commands=["/grill-me"]`, `native_plugins=true`, `sidecar_ui=true`, `skills_discovery=true`, `mcp=true`, `background_daemon_flag="IsDaemon=true"`.

## Detection Signals
- Global rules file: `~/.gemini/AGENTS.md`
- Environment / config hints: `AGENT_HARNESS=antigravity`, `ANTIGRAVITY_SESSION` (if set), or `~/.gemini/`
- Native tool hints: `ask_question`, `generative_ui`, `run_command(..., IsDaemon=...)`, `<skills>` prompt block

## Interactive Gate & Visual Previews
- **Decision Gate (Always Use `ask_question`):** Whenever you ask the user a question, check preferences, or present choices/trade-offs (`D1`/`D2`), always invoke `ask_question` with `is_multi_select: true` as your active tool call in that turn (call `ask_question` before finishing your reply so the interactive picker always opens).
- **Grilling Loop (`ask_question` Multi-Round):** Whenever the user asks to be grilled or asks what they are missing, run the multi-round `Locked: D1=... | Newly Unlocked: D3...` interview directly through `ask_question(..., is_multi_select: true)` across rounds (you may also mention `/grill-me` as a user-only shortcut).
- **Visual Previews & Diagrams:** Use `generative_ui` (load `skills/interactive-gate/references/generative-ui.md` — `<agent-embed>` for `<= 450px` inline widgets with allowlisted Tailwind URL `https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js` and inlined `%LOCALAPPDATA%\SharedLibraries` assets); use `archify` for system architecture HTML exports to `%USERPROFILE%\Downloads\`.

## Host Quirks, MCP & Plugins
- **Background Shells:** Never pass `IsDaemon=true` on `run_command` for persistent servers — manage long-lived services via `server-manager` or external detached scripts.
- **Skills & Plugins:** Scans `~/.gemini/config/skills`, `~/.gemini/config/plugins`, and `~/.agents/skills`; keep plugin skills out of `~/.agents/skills` to prevent duplicate entries.
- **MCP (`antigravity_json`):** Config at `~/.gemini/config/mcp_config.json` (`serverUrl`, `disabled: false`). `context7` is plugin-provided (`~/.gemini/config/plugins/context7`) — skip duplicating `context7` in `mcp_config.json`. Legacy `~/.gemini/config/skills.json` entries pointing to `~/.agent-templates/skills` are auto-pruned.
- **Sidecar UIs:** Built-in `sidecar://` panels (e.g., `plugins/llm/` Explorer) are supported.
