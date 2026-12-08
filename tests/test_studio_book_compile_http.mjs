import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { buildServer } from '../Aasha-AI/server/server.js';
import {
  fetchStudioCompileJobs,
  loadStudioCompileJobsIntoPwa,
  renderBookCompilerStudioPanel,
  renderHitlReviewQueuePanel,
  submitBookCompileJob,
} from '../Aasha-AI/aasha-student-pwa/src/app.js';
import {
  enqueueCustomPdfMastery,
  syncCustomPdfMasteryWithServer,
} from '../Aasha-AI/aasha-student-pwa/src/sync.js';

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

  // 4. Test ?chapter=1 query param & PWA Studio Uploader helpers
  const ch1Res = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html?chapter=1`
  );
  assert.equal(ch1Res.status, 200);
  const panelHtml = renderBookCompilerStudioPanel([executed]);
  assert.ok(panelHtml.includes('id="studio-book-compiler-panel"'));
  assert.ok(panelHtml.includes('id="studio-book-compile-btn"'));
  const uiCompile = await submitBookCompileJob({
    pdfName: 'Class5_UI_Book.pdf',
    subject: 'math',
    grade: 5,
    board: 'NCERT',
    bookText: 'Chapter 1: Fractions. Half of 100 is 50.\n\nChapter 2: Area. Area of 4 by 5 rectangle is 20.'
  }, address, fetch);
  assert.equal(uiCompile.ok, true, JSON.stringify(uiCompile));
  assert.equal(uiCompile.executionStatus, 'COMPILED_READY');
  assert.ok(uiCompile.modules.length >= 2);

  // 5. GET /api/studio/pdf-compile-jobs returns jobs with parsed modules
  const jobsRes = await fetch(`${address}/api/studio/pdf-compile-jobs`);
  assert.equal(jobsRes.status, 200);
  const jobsData = await jobsRes.json();
  assert.ok(Array.isArray(jobsData.jobs) && jobsData.jobs.length >= 2);
  const compiledJob = jobsData.jobs.find((j) => j.jobId === created.jobId);
  assert.ok(compiledJob, 'Expected created job in /api/studio/pdf-compile-jobs');
  assert.ok(Array.isArray(compiledJob.modules) && compiledJob.modules.length >= 1);

  // 6. fetchStudioCompileJobs, loadStudioCompileJobsIntoPwa, and renderHitlReviewQueuePanel mount
  const fetchedJobs = await fetchStudioCompileJobs(address, fetch);
  assert.equal(fetchedJobs.ok, true);
  assert.ok(Array.isArray(fetchedJobs.jobs) && fetchedJobs.jobs.length >= 2);
  assert.ok(Array.isArray(fetchedJobs.jobs[0].modules) && fetchedJobs.jobs[0].modules.length >= 1);

  const offlineJobs = await fetchStudioCompileJobs(address, async () => {
    throw new Error('OFFLINE');
  });
  assert.deepEqual(offlineJobs, { ok: false, jobs: [] });

  const hitlHtml = renderHitlReviewQueuePanel([], [], address);
  assert.ok(hitlHtml.includes('id="studio-book-compiler-host"'));
  assert.ok(hitlHtml.includes('id="studio-book-compiler-panel"'));

  const mockHostEl = { innerHTML: '' };
  const mockRoot = {
    querySelector: (sel) => (sel === '#studio-book-compiler-host' ? mockHostEl : null),
  };
  const loadedRes = await loadStudioCompileJobsIntoPwa(mockRoot, address, fetch);
  assert.equal(loadedRes.ok, true);
  assert.ok(mockHostEl.innerHTML.includes('id="studio-book-compiler-panel"'));
  assert.ok(mockHostEl.innerHTML.includes(created.jobId));

  // 7. POST /api/student/custom-pdf-mastery -> GET /api/student/custom-pdf-mastery/:studentId
  const studentId = 'student-custom-book-1';
  const chapterId = String(compiledJob.modules[0].chapter_id || compiledJob.modules[0].id || 'ch-1');
  const masteryPostRes = await fetch(`${address}/api/student/custom-pdf-mastery`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      studentId,
      jobId: created.jobId,
      chapterId,
      scorePct: 92,
      wmTapHits: 3,
    }),
  });
  assert.equal(masteryPostRes.status, 200);
  const masteryPostData = await masteryPostRes.json();
  assert.equal(masteryPostData.status, 'ok');
  assert.equal(masteryPostData.studentId, studentId);
  assert.equal(masteryPostData.jobId, created.jobId);
  assert.equal(masteryPostData.chapterId, chapterId);
  assert.equal(masteryPostData.scorePct, 92);
  assert.equal(masteryPostData.wmTapHits, 3);
  assert.equal(masteryPostData.coinsAwarded, 15);
  assert.ok(masteryPostData.mastery_sha256);

  const masteryGetRes = await fetch(`${address}/api/student/custom-pdf-mastery/${encodeURIComponent(studentId)}`);
  assert.equal(masteryGetRes.status, 200);
  const masteryGetData = await masteryGetRes.json();
  assert.equal(masteryGetData.studentId, studentId);
  assert.ok(Array.isArray(masteryGetData.entries) && masteryGetData.entries.length >= 1, JSON.stringify(masteryGetData));
  assert.equal(masteryGetData.entries[0].jobId, created.jobId);
  assert.equal(masteryGetData.entries[0].chapterId, chapterId);
  assert.equal(masteryGetData.entries[0].scorePct, 92);
  assert.equal(masteryGetData.entries[0].wmTapHits, 3);

  // 8. Offline custom-pdf-mastery queuing -> syncCustomPdfMasteryWithServer replay -> GET confirmation
  const offlineStudentId = 'student-custom-book-offline-2';
  const syncState = {};
  const q1 = enqueueCustomPdfMastery(syncState, {
    studentId: offlineStudentId,
    jobId: created.jobId,
    chapterId,
    scorePct: 75,
    wmTapHits: 1,
  });
  assert.equal(q1, 1);
  // Upsert same (studentId|jobId|chapterId) key
  const q2 = enqueueCustomPdfMastery(syncState, {
    studentId: offlineStudentId,
    jobId: created.jobId,
    chapterId,
    scorePct: 96,
    wmTapHits: 4,
  });
  assert.equal(q2, 1);
  assert.equal(syncState.customPdfOutbox[0].scorePct, 96);
  assert.equal(syncState.customPdfOutbox[0].wmTapHits, 4);
  assert.ok(syncState.customPdfOutbox[0].queuedAt);

  // Offline failure leaves entry queued
  const offlineSync = await syncCustomPdfMasteryWithServer(syncState, address, async () => {
    throw new Error('OFFLINE');
  });
  assert.deepEqual(offlineSync, { ok: false, syncedCount: 0, remainingCount: 1 });
  assert.equal(syncState.customPdfOutbox.length, 1);

  // Replay against live POST /api/student/custom-pdf-mastery
  const liveSync = await syncCustomPdfMasteryWithServer(syncState, address, fetch);
  assert.deepEqual(liveSync, { ok: true, syncedCount: 1, remainingCount: 0 });
  assert.equal(syncState.customPdfOutbox.length, 0);
  assert.equal(syncState.syncedCustomPdfMastery.length, 1);
  assert.equal(syncState.syncedCustomPdfMastery[0].coinsAwarded, 15);

  // Confirm persisted mastery & coins via GET /api/student/custom-pdf-mastery/:studentId
  const offlineGetRes = await fetch(
    `${address}/api/student/custom-pdf-mastery/${encodeURIComponent(offlineStudentId)}`
  );
  assert.equal(offlineGetRes.status, 200);
  const offlineGetData = await offlineGetRes.json();
  assert.equal(offlineGetData.studentId, offlineStudentId);
  assert.ok(offlineGetData.entries.length >= 1);
  assert.equal(offlineGetData.entries[0].jobId, created.jobId);
  assert.equal(offlineGetData.entries[0].chapterId, chapterId);
  assert.equal(offlineGetData.entries[0].scorePct, 96);
  assert.equal(offlineGetData.entries[0].wmTapHits, 4);
  assert.equal(offlineGetData.entries[0].coinsAwarded, 15);

  // 409 conflict also removes entry from outbox and records in syncedCustomPdfMastery
  enqueueCustomPdfMastery(syncState, {
    studentId: offlineStudentId,
    jobId: created.jobId,
    chapterId,
    scorePct: 96,
    wmTapHits: 4,
  });
  const conflictSync = await syncCustomPdfMasteryWithServer(syncState, address, async () => ({
    ok: false,
    status: 409,
    json: async () => ({ error: 'DUPLICATE_CUSTOM_PDF_MASTERY' }),
  }));
  assert.deepEqual(conflictSync, { ok: true, syncedCount: 1, remainingCount: 0 });
  assert.equal(syncState.customPdfOutbox.length, 0);
  assert.equal(syncState.syncedCustomPdfMastery.length, 2);

  console.log('✅ Studio Book-to-HTML5 Compile & Serve HTTP Test PASSED (8/8)');
} finally {
  await app.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
