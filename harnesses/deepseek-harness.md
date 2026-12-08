# Harness Profile: DeepSeek Harness (`deepseek-harness`)
Capabilities: `structured_question=false`, `multi_select_question=false`, `inline_html_ui=false`, `slash_commands=[]`, `native_plugins=false`, `sidecar_ui=false`, `skills_discovery=false`, `mcp=false`, `background_daemon_flag=null`.

## Detection Signals
- Global rules file: `~/.dsh/AGENTS.md`
- Environment / config hints: `AGENT_HARNESS=deepseek-harness` or `~/.dsh/`
- Native tool hints: none (standard shell/file tools only)

## Interactive Gate & Visual Previews
- **Decision Gate:** No native `ask_question` picker; load `skills/interactive-gate/references/nato-fallback.md` and emit a Single-Pass Merged NATO Agenda (`ALPHA`, `BRAVO`, ...) with `[Pick One]` / `[Multiple]` / `[Yes / No]` / `[Confirm]` tags.
- **Visual Previews:** No inline HTML widget embed; save standalone previews to `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` only when requested.

## Host Quirks, MCP & Plugins
- **Protected Layout (`~/.dsh/`):** Never delete or overwrite `.credentials.yaml`, `profiles/`, or `dsh-runtimes/` inside `~/.dsh/`.
- **Skills Resolution:** No auto-discovered `skills_root`; read playbooks directly on demand from `%USERPROFILE%\.agent-framework\skills\<name>\SKILL.md` (and `plugins/`).
- **MCP:** `mcp.format="none"` — skipped by `sync_mcps.py` and omitted from `ecosystem_doctor.py` core MCP drift checks.
