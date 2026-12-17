import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const Database = require('../Aasha-AI/server/node_modules/better-sqlite3');

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-studio-pdf-persist-'));
const dbPath = path.join(tmpDir, 'studio_persist_test.db');
process.env.AASHA_DB_PATH = dbPath;

const { buildServer } = await import('../Aasha-AI/server/server.js');
const app = buildServer();
const baseUrl = await app.listen({ port: 0, host: '127.0.0.1' });

const jobId = `PDFJOB-TEST-PERSIST-${Date.now()}`;
const jobDir = path.resolve(process.cwd(), 'Aasha-AI/aasha-pipeline-with-master-json/output/g77_studio_jobs', jobId);

try {
  // 1. Create studio PDF compile job with bookText
  const createRes = await fetch(`${baseUrl}/api/studio/pdf-compile-job`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      jobId,
      pdfName: 'Chapter 1: Force and Pressure',
      subject: 'science',
      grade: 8,
      board: 'NCERT',
      bookText: [
        'Chapter 1: Force and Pressure',
        'A push or a pull on an object is called a force.',
        'Forces can change the state of motion or shape of an object.',
        'Pressure equals force divided by area on which it acts (P = F / A).',
        'Exercise 1: What is the SI unit of pressure? Answer: Pascal.',
      ].join('\n'),
    }),
  });
  assert.equal(createRes.status, 200);
  const createJson = await createRes.json();
  assert.equal(createJson.jobId, jobId);
  assert.equal(createJson.queueStatus, 'QUEUED_FOR_7AGENT_ORCHESTRATOR');

  // 2. Execute compilation pipeline with companion v6 .kpack emission
  const tmpHitlDir = path.join(tmpDir, 'hitl_queue');
  const execRes = await fetch(`${baseUrl}/api/studio/pdf-compile-job/${encodeURIComponent(jobId)}/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ emitKpack: true, hitlDir: tmpHitlDir }),
  });
  assert.equal(execRes.status, 200);
  const execJson = await execRes.json();
  assert.equal(execJson.executionStatus, 'COMPILED_READY');
  assert.equal(execJson.qaPassed, true);
  assert.equal(execJson.under20MiB, true);
  assert.equal(execJson.zeroExternalUrls, true);
  assert.equal(execJson.governanceState, 'READY_FOR_REVIEW');
  assert.ok(Array.isArray(execJson.persistedChapters) && execJson.persistedChapters.length >= 1);

  const firstChapter = execJson.persistedChapters[0];
  assert.ok(firstChapter.chapterId);
  assert.equal(firstChapter.governanceState, 'READY_FOR_REVIEW');
  assert.ok(Array.isArray(execJson.kpackArtifacts) && execJson.kpackArtifacts.length >= 1, 'kpackArtifacts must be emitted');
  const kArt = execJson.kpackArtifacts[0];
  assert.equal(kArt.releaseStatus, 'PENDING_REVIEW');
  assert.ok(kArt.bytes > 0 && kArt.bytes <= 15 * 1024 * 1024, 'companion .kpack must be <= 15 MiB');
  assert.ok(fs.existsSync(kArt.stagedKpackPath) && fs.existsSync(kArt.reviewManifestPath), 'staged .kpack and review manifest must exist');

  // 3. Verify SQLite persistence in studio_pdf_jobs and studio_compiled_chapters
  const testDb = new Database(dbPath);
  try {
    const jobRow = testDb.prepare('SELECT * FROM studio_pdf_jobs WHERE job_id = ?').get(jobId);
    assert.ok(jobRow, 'studio_pdf_jobs row must exist');
    assert.equal(jobRow.status, 'COMPILED_READY');
    assert.ok(jobRow.chapters_json, 'chapters_json must be persisted');

    const chRow = testDb.prepare(
      'SELECT * FROM studio_compiled_chapters WHERE job_id = ? AND chapter_id = ?'
    ).get(jobId, firstChapter.chapterId);
    assert.ok(chRow, 'studio_compiled_chapters row must exist');
    assert.equal(chRow.qa_passed, 1);
    assert.equal(chRow.under_20mib, 1);
    assert.equal(chRow.zero_external_urls, 1);
    const tlnParsed = JSON.parse(chRow.tln_json);
    assert.equal(tlnParsed.source_job_id, jobId);
    assert.equal(tlnParsed.governance_state, 'READY_FOR_REVIEW');
    assert.equal(tlnParsed.kpack_path, kArt.kpackPath);
    assert.equal(tlnParsed.staged_kpack_path, kArt.stagedKpackPath);
  } finally {
    testDb.close();
  }

  // 4. Verify governance state endpoint reflects CREATED -> READY_FOR_REVIEW
  const govRes = await fetch(`${baseUrl}/api/governance/chapters/${encodeURIComponent(firstChapter.chapterId)}`);
  assert.equal(govRes.status, 200);
  const govJson = await govRes.json();
  assert.equal(govJson.currentState, 'READY_FOR_REVIEW');
  assert.ok(govJson.transitions.length >= 1);
  assert.equal(govJson.transitions[0].from_state, 'CREATED');
  assert.equal(govJson.transitions[0].to_state, 'READY_FOR_REVIEW');

  console.log('✅ Studio PDF Pipeline Persistence (studio_pdf_jobs + studio_compiled_chapters + governance) PASSED');
} finally {
  await app.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
  if (fs.existsSync(jobDir)) {
    fs.rmSync(jobDir, { recursive: true, force: true });
  }
}
