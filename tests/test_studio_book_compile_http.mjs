import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { buildServer } from '../Aasha-AI/server/server.js';

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-studio-book-'));
const dbPath = path.join(tmpDir, 'test_studio_book.db');
const app = await buildServer({ dbPath });
const address = await app.listen({ port: 0, host: '127.0.0.1' });

try {
  // 1. Queue a real kids school book compilation job with raw bookText
  const createRes = await fetch(`${address}/api/studio/pdf-compile-job`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      pdfName: 'Class4_Water_Book.pdf',
      subject: 'science',
      grade: 4,
      board: 'NCERT',
      bookText:
        'Chapter 1: Water and Evaporation. Water evaporates when heated by sunlight. ' +
        'Condensation forms clouds in the sky. Rainwater harvesting saves 200 liters per tank.',
    }),
  });
  assert.equal(createRes.status, 200);
  const created = await createRes.json();
  assert.equal(created.status, 'ok');
  assert.ok(created.jobId);

  // 2. Execute the real book-to-HTML5 compiler through the Studio API
  const execRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/execute`,
    { method: 'POST' }
  );
  const execBody = await execRes.text();
  assert.equal(execRes.status, 200, `Unexpected execute status: ${execBody}`);
  const executed = JSON.parse(execBody);
  assert.equal(executed.status, 'ok');
  assert.equal(executed.executionStatus, 'COMPILED_READY');
  assert.ok(Array.isArray(executed.modules) && executed.modules.length >= 1);
  assert.equal(executed.under20MiB, true);
  assert.equal(executed.zeroExternalUrls, true);
  assert.equal(executed.qaPassed, true);

  // 3. Fetch the compiled pre-embedded offline HTML5 module directly
  const htmlRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html`
  );
  assert.equal(htmlRes.status, 200);
  assert.ok(htmlRes.status === 200);
  const html = await htmlRes.text();
  assert.ok(html.includes('aasha-word-panel'), 'Compiled HTML must include LLE #aasha-word-panel');
  assert.ok(html.includes('AASHA_TLN'), 'Compiled HTML must include AASHA_TLN event bus');
  assert.ok(!html.includes('Maths · Class 8 · Ch 11'), 'Compiled HTML must have zero template leakage');

  console.log('✅ Studio Book-to-HTML5 Compile & Serve HTTP Test PASSED (3/3)');
} finally {
  await app.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
