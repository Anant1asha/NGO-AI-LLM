#!/usr/bin/env node
/**
 * scripts/export_kpack_html.mjs
 * Exports a .kpack SQLite bundle into a standalone, zero-CDN HTML5 previewer
 * for visual human review in Chrome.
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { resolvePythonBin } from './lib/python_bin.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');

function readKpackViaPython(kpackPath) {
  const pythonBin = resolvePythonBin(ROOT_DIR);
  const pyCode = `
import json, sqlite3, sys
conn = sqlite3.connect(sys.argv[1])
conn.row_factory = sqlite3.Row
cur = conn.cursor()
meta = [dict(r) for r in cur.execute("SELECT * FROM chapter_meta").fetchall()]
blocks = [dict(r) for r in cur.execute("SELECT * FROM learning_blocks").fetchall()]
labs = [dict(r) for r in cur.execute("SELECT * FROM interactive_labs").fetchall()]
conn.close()
print(json.dumps({"meta": meta[0] if meta else {}, "blocks": blocks, "labs": labs}))
`;
  const stdout = execFileSync(pythonBin, ['-c', pyCode, kpackPath], {
    cwd: ROOT_DIR,
    encoding: 'utf-8',
  });
  return JSON.parse(stdout);
}

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function findPrototypeTemplate(chapterId, blocks) {
  const protoDir = 'G:\\My Drive\\HTML prototype learning';
  if (!fs.existsSync(protoDir)) return null;
  const corpus = (
    String(chapterId || '') +
    ' ' +
    (blocks || []).map((b) => `${b.title || ''} ${b.content_en || ''}`).join(' ')
  ).toLowerCase();

  const conceptMap = [
    { keys: ['fraction', 'rational', 'numerator', 'denominator'], file: 'Aasha_Fractions_v8.html' },
    { keys: ['exponent', 'power'], file: 'Exponents_Powers.html' },
    { keys: ['linear', 'equation'], file: 'Linear_Equations.html' },
  ];

  for (const entry of conceptMap) {
    if (entry.keys.some((k) => corpus.includes(k))) {
      const candidate = path.join(protoDir, entry.file);
      if (fs.existsSync(candidate)) return candidate;
    }
  }
  return null;
}

export function exportKpackToHtml(kpackPath, outHtmlPath) {
  const absKpack = path.resolve(kpackPath);
  if (!fs.existsSync(absKpack)) {
    throw new Error(`kpack not found: ${absKpack}`);
  }
  const data = readKpackViaPython(absKpack);
  const meta = data.meta || {};
  const chapterId = meta.chapter_id || path.basename(absKpack, '.kpack');
  const status = meta.release_status || 'PENDING_REVIEW';

  const protoPath = findPrototypeTemplate(`${chapterId} ${path.basename(absKpack, '.kpack')}`, data.blocks);
  const unifiedTemplatePath = path.join(
    ROOT_DIR,
    'Aasha-AI',
    'aasha-pipeline-with-master-json',
    'template',
    'aasha-book-unified-template.html'
  );
  const templateToUse = protoPath || (fs.existsSync(unifiedTemplatePath) ? unifiedTemplatePath : null);
  if (templateToUse) {
    let protoHtml = fs.readFileSync(templateToUse, 'utf-8');
    const payloadScript = `<script>window.__AASHA_KPACK_DATA__ = ${JSON.stringify(data)};</script>`;
    protoHtml = protoHtml.includes('</head>')
      ? protoHtml.replace('</head>', `${payloadScript}\n</head>`)
      : `${payloadScript}\n${protoHtml}`;
    fs.mkdirSync(path.dirname(outHtmlPath), { recursive: true });
    fs.writeFileSync(outHtmlPath, protoHtml, 'utf-8');
    return {
      ok: true,
      mode: protoPath ? 'prototype_matched' : 'unified_arena_template',
      template: path.basename(templateToUse),
      outHtmlPath,
      bytes: Buffer.byteLength(protoHtml, 'utf-8'),
    };
  }

  const blocksHtml = (data.blocks || [])
    .map(
      (b, i) => `
      <section class="card block-card" data-block="${escapeHtml(b.block_id)}">
        <div class="card-header">
          <span class="badge">Block ${i + 1}</span>
          <h2>${escapeHtml(b.title)}</h2>
        </div>
        <div class="lang-en">${escapeHtml(b.content_en).replace(/\n/g, '<br>')}</div>
        <div class="lang-hi" style="display:none;">${escapeHtml(b.content_hi).replace(/\n/g, '<br>')}</div>
      </section>`
    )
    .join('\n');

  const labsHtml = (data.labs || [])
    .map(
      (l) => `
      <section class="card lab-card" data-lab="${escapeHtml(l.lab_id)}">
        <div class="card-header">
          <span class="badge badge-lab">Lab: ${escapeHtml(l.lab_id)}</span>
        </div>
        <div class="lab-stage">${l.html_payload || ''}</div>
      </section>`
    )
    .join('\n');

  const html = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AASHA Review — ${escapeHtml(chapterId)}</title>
  <style>
    :root { --bg: #0f172a; --card: #1e293b; --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8; --warn: #f59e0b; }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }
    header { position: sticky; top: 0; z-index: 10; background: #020617; border-bottom: 1px solid #334155; padding: 12px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }
    .status-pill { padding: 6px 12px; border-radius: 999px; font-weight: 700; font-size: 12px; background: var(--warn); color: #000; }
    button { min-width: 44px; min-height: 44px; padding: 8px 16px; border-radius: 8px; border: 1px solid var(--accent); background: transparent; color: var(--accent); font-weight: 600; cursor: pointer; }
    button.active { background: var(--accent); color: #020617; }
    main { max-width: 960px; margin: 24px auto; padding: 0 16px; display: grid; gap: 16px; }
    .card { background: var(--card); border: 1px solid #334155; border-radius: 12px; padding: 20px; }
    .card-header { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
    .card-header h2 { margin: 0; font-size: 18px; }
    .badge { background: #0ea5e9; color: #020617; padding: 3px 10px; border-radius: 6px; font-size: 12px; font-weight: 700; }
    .badge-lab { background: #22c55e; }
    .lab-stage { padding: 12px; background: #0f172a; border-radius: 8px; border: 1px dashed #475569; }
  </style>
</head>
<body>
  <header>
    <div>
      <strong>${escapeHtml(chapterId)}</strong>
      <span class="status-pill">${escapeHtml(status)}</span>
    </div>
    <div>
      <button id="btnEn" class="active" onclick="setLang('en')">English</button>
      <button id="btnHi" onclick="setLang('hi')">हिन्दी</button>
    </div>
  </header>
  <main>
    ${blocksHtml}
    ${labsHtml}
  </main>
  <script>
    function setLang(lang) {
      document.querySelectorAll('.lang-en').forEach(el => el.style.display = lang === 'en' ? '' : 'none');
      document.querySelectorAll('.lang-hi').forEach(el => el.style.display = lang === 'hi' ? '' : 'none');
      document.getElementById('btnEn').classList.toggle('active', lang === 'en');
      document.getElementById('btnHi').classList.toggle('active', lang === 'hi');
    }
  </script>
</body>
</html>`;

  fs.mkdirSync(path.dirname(outHtmlPath), { recursive: true });
  fs.writeFileSync(outHtmlPath, html, 'utf-8');
  return { ok: true, outHtmlPath, bytes: Buffer.byteLength(html, 'utf-8') };
}

const isMain = Boolean(
  process.argv[1] && path.resolve(process.argv[1]).toLowerCase() === path.resolve(__filename).toLowerCase()
);

if (isMain) {
  const kpackArg = process.argv[2];
  if (!kpackArg) {
    console.error('Usage: node scripts/export_kpack_html.mjs <path-to.kpack> [out.html]');
    process.exit(1);
  }
  const absKpack = path.resolve(kpackArg);
  const outArg = process.argv[3] || absKpack.replace(/\.kpack$/i, '_preview.html');
  const res = exportKpackToHtml(absKpack, path.resolve(outArg));
  console.log(JSON.stringify(res, null, 2));
}
