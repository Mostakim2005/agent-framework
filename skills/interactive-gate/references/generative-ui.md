# Live Visual Previews (`generative_ui` + Offline `SharedLibraries`)

Load this reference when a Path B decision or Path C request involves **UI/UX, layout, theme, visual hierarchy, or interactive flow**. Render a compact live preview **above** the `ask_question` prompt so the user sees and interacts with the options before deciding:

- **Inline Widget (`<= 450px` tall):** Write a self-contained HTML artifact (`UserFacing: true`, `RequestFeedback: false`) using Antigravity's allowlisted Tailwind script (`https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js`), flush transparent body (`bg-transparent text-[var(--foreground)] p-0 m-0`), and semantic Light/Dark tokens (`--card`, `--card-border`, `--foreground`, `--muted-foreground`, `--primary`), then embed via `<agent-embed src="file:///<artifact_path>/widget.html"></agent-embed>`.
- **Standalone Artifact (`> 450px` tall):** Omit `<agent-embed>` and link the side-pane artifact when full-page space is needed.
- **Offline Library Inlining (Bypass CDN CSP Blocks):** `generative_ui` blocks external CDNs and `file://` `<script src>` tags. Whenever a preview benefits from reactivity, charts, SVG graphs, or Markdown rendering, **inline** the minified bundle directly from `%LOCALAPPDATA%\SharedLibraries` (`libraries.json`) inside `<script>...</script>`:
  - *Small / inline-ready:* `alpinejs\alpine.min.js` (~44 KB), `marked\marked.min.js` (~39 KB), `vue\vue.global.prod.js` (~154 KB), `chartjs`, `lucide\lucide.min.js`, `d3\d3.min.js` (~273 KB).
  - *Heavy / standalone-preferred:* `threejs\three.module.min.js` (~675 KB) or `mermaid` — save as a standalone preview in `%USERPROFILE%\Downloads\<Repo Title Case> - <Topic> Preview.html` rather than bloating an inline chat widget or polluting the repo.
- Remember: `generative_ui` is a sandboxed preview (it does not submit form state back to the agent) — always pair it with `ask_question` below to capture the user's structured decision.
