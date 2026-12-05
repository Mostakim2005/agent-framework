import { execFile } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { promisify } from 'node:util';
import { SidecarApp, Response } from 'sidecar_sdk';

const execFileAsync = promisify(execFile);

function resolveDbManagerRoot() {
  const envDir = process.env.DATABASE_MANAGER_DIR;
  if (envDir && existsSync(envDir)) return envDir;

  const regPath = join(homedir(), '.local', 'share', 'ecosystem-registry.json');
  if (existsSync(regPath)) {
    try {
      const reg = JSON.parse(readFileSync(regPath, 'utf-8'));
      const repo = reg?.apps?.databaseManager?.repo;
      if (repo && existsSync(repo)) return repo;
    } catch {
      // fall through to default path
    }
  }
  return join(homedir(), 'Documents', 'Agentic Harness', 'Database Manager');
}

function resolvePrefsPath() {
  return process.env.LLM_EXPLORER_PREFS_PATH || join(homedir(), '.local', 'share', 'llm-explorer-prefs.json');
}

function sanitizePrefs(raw) {
  const src = raw && typeof raw === 'object' && !Array.isArray(raw) ? raw : {};
  const out = {};
  if (Array.isArray(src.hiddenItems)) {
    out.hiddenItems = [...new Set(src.hiddenItems.filter((x) => typeof x === 'string').slice(0, 5000))];
  }
  if (src.hiddenCols === null || Array.isArray(src.hiddenCols)) {
    out.hiddenCols = src.hiddenCols === null
      ? null
      : [...new Set(src.hiddenCols.filter((x) => typeof x === 'string').slice(0, 64))];
  }
  if (src.theme === 'light' || src.theme === 'dark' || src.theme === null) {
    out.theme = src.theme;
  }
  if (src.colorBy === 'family' || src.colorBy === 'provider') {
    out.colorBy = src.colorBy;
  }
  return out;
}

function loadPrefs() {
  const p = resolvePrefsPath();
  if (!existsSync(p)) return {};
  try {
    return sanitizePrefs(JSON.parse(readFileSync(p, 'utf-8')));
  } catch {
    return {};
  }
}

function savePrefs(raw) {
  const p = resolvePrefsPath();
  const merged = { ...loadPrefs(), ...sanitizePrefs(raw) };
  mkdirSync(dirname(p), { recursive: true });
  const tmp = `${p}.tmp.${process.pid}`;
  writeFileSync(tmp, JSON.stringify(merged, null, 2) + '\n', 'utf-8');
  renameSync(tmp, p);
  return merged;
}

function getSidecarHtml(dbRoot) {
  const shellPath = join(dbRoot, 'web', 'ai', 'viewers', 'model_explorer_shell.html');
  if (!existsSync(shellPath)) {
    return `<!doctype html><html><body style="font-family:sans-serif;background:#0b0f17;color:#e8eef8;padding:16px;">
      <h2>Database Manager shell not found</h2>
      <p>Expected: <code>${shellPath}</code></p>
    </body></html>`;
  }
  const prefsJson = JSON.stringify(loadPrefs()).replace(/<\//g, '<\\/');
  let html = readFileSync(shellPath, 'utf-8');
  // Inject preload + persisted disk preferences before the shell's FOUC script runs.
  html = html.replace(
    '<head>',
    `<head>\n  <script src="/preload.js"></script>\n  <script>window.__LLM_SHELL_PREFS__ = ${prefsJson};</script>`,
  );
  html = html.replace('../vendor/chart.umd.min.js', '/vendor/chart.umd.min.js');
  html = html.replace('href="../index.html"', 'href="http://127.0.0.1:8770/ai/index.html" target="_blank" rel="noopener"');
  return html;
}

process.on('uncaughtException', (err) => {
  console.error('[llm_explorer] uncaughtException:', err);
});
process.on('unhandledRejection', (err) => {
  console.error('[llm_explorer] unhandledRejection:', err);
});

const app = new SidecarApp();

app.page('/', () => {
  const dbRoot = resolveDbManagerRoot();
  return new Response(getSidecarHtml(dbRoot), {
    contentType: 'text/html; charset=utf-8',
    headers: { 'Cache-Control': 'no-store' },
  });
});

app.page('/vendor/chart.umd.min.js', () => {
  const dbRoot = resolveDbManagerRoot();
  const chartPath = join(dbRoot, 'web', 'ai', 'vendor', 'chart.umd.min.js');
  if (!existsSync(chartPath)) {
    return new Response('/* chart.umd.min.js not found */', {
      status: 404,
      contentType: 'application/javascript; charset=utf-8',
    });
  }
  return new Response(readFileSync(chartPath, 'utf-8'), {
    contentType: 'application/javascript; charset=utf-8',
    headers: { 'Cache-Control': 'public, max-age=3600' },
  });
});

app.api('/api/ai', async () => {
  const dbRoot = resolveDbManagerRoot();
  const jsonPath = join(dbRoot, 'data', 'ai', 'models_master.json');
  if (existsSync(jsonPath)) {
    return new Response(readFileSync(jsonPath, 'utf-8'), {
      contentType: 'application/json; charset=utf-8',
      headers: { 'Cache-Control': 'no-store' },
    });
  }
  const resp = await fetch('http://127.0.0.1:8770/api/ai');
  if (!resp.ok) throw new Error(`Database Manager HTTP ${resp.status}`);
  return await resp.json();
}, 'GET');

app.api('/api/prefs', async () => new Response(JSON.stringify(loadPrefs()), {
  contentType: 'application/json; charset=utf-8',
  headers: { 'Cache-Control': 'no-store' },
}), 'GET');

app.api('/api/prefs', async (data) => ({ ok: true, prefs: savePrefs(data) }), 'POST');

app.api('/api/refresh', async () => {
  const dbRoot = resolveDbManagerRoot();
  const script = join(dbRoot, 'src', 'scrapers', 'multi_site_ai.py');
  const { stdout, stderr } = await execFileAsync('python', [script, '--live', '--apply'], {
    cwd: dbRoot,
    timeout: 90_000,
  });
  return { ok: true, output: (stdout || stderr || '').trim() };
}, 'POST');

app.run();
