import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { buildServer } from '../Aasha-AI/server/server.js';
import {
  buildStudioBatchBenchmarksExportPayload,
  createStudioLanPackShare,
  exportCustomPdfCohortPack,
  fetchStudioBatchBenchmarks,
  fetchStudioBookIndex,
  fetchStudioCompileJobs,
  handleCustomPdfMasteryMessage,
  importCustomPdfCohortPack,
  loadStudioCompileJobsIntoPwa,
  recordStudioBatchBenchmark,
  renderBookCompilerStudioPanel,
  renderHitlReviewQueuePanel,
  submitBookCompileJob,
  summarizeStudioJobsForBenchmark,
  wireBookCompilerStudioHandlers,
} from '../Aasha-AI/aasha-student-pwa/src/app.js';
import {
  enqueueCustomPdfMastery,
  syncCustomPdfMasteryWithServer,
} from '../Aasha-AI/aasha-student-pwa/src/sync.js';

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-studio-book-'));
const dbPath = path.join(tmpDir, 'test_studio_book.db');
const app = await buildServer({ dbPath });
const address = await app.listen({ port: 0, host: '127.0.0.1' });

const STAFF_PIN = process.env.AASHA_STAFF_PIN || '1080';

try {
  // 0. Negative 403 INVALID_STAFF_PIN enforcement across protected Studio compile/serve endpoints
  const unauthCreateRes = await fetch(`${address}/api/studio/pdf-compile-job`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      pdfName: 'Unauthorized_Book.pdf',
      subject: 'science',
      grade: 4,
      board: 'NCERT',
      bookText: 'Chapter 1: Test',
    }),
  });
  assert.equal(unauthCreateRes.status, 403);
  assert.equal((await unauthCreateRes.json()).error, 'INVALID_STAFF_PIN');

  // 1. Queue a real kids school book compilation job with raw bookText
  const createRes = await fetch(`${address}/api/studio/pdf-compile-job`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'x-staff-pin': STAFF_PIN },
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

  const badExecRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/execute`,
    { method: 'POST', headers: { 'x-staff-pin': '0000' } }
  );
  assert.equal(badExecRes.status, 403);
  assert.equal((await badExecRes.json()).error, 'INVALID_STAFF_PIN');

  // 2. Execute the real book-to-HTML5 compiler through the Studio API
  const execRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/execute`,
    { method: 'POST', headers: { 'x-staff-pin': STAFF_PIN } }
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

  const unauthHtmlRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html`
  );
  assert.equal(unauthHtmlRes.status, 403);
  assert.equal((await unauthHtmlRes.json()).error, 'INVALID_STAFF_PIN');

  // 3. Fetch the compiled pre-embedded offline HTML5 module directly
  const htmlRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html?staffPin=${encodeURIComponent(STAFF_PIN)}`
  );
  assert.equal(htmlRes.status, 200);
  assert.ok(htmlRes.status === 200);
  const html = await htmlRes.text();
  assert.ok(html.includes('aasha-word-panel'), 'Compiled HTML must include LLE #aasha-word-panel');
  assert.ok(html.includes('AASHA_TLN'), 'Compiled HTML must include AASHA_TLN event bus');
  assert.ok(!html.includes('Maths · Class 8 · Ch 11'), 'Compiled HTML must have zero template leakage');

  // 4. Test ?chapter=1 query param & PWA Studio Uploader helpers
  const ch1Res = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html?chapter=1&staffPin=${encodeURIComponent(STAFF_PIN)}`
  );
  assert.equal(ch1Res.status, 200);
  const panelHtml = renderBookCompilerStudioPanel([executed]);
  assert.ok(panelHtml.includes('id="studio-book-compiler-panel"'));
  assert.ok(panelHtml.includes('id="studio-book-compile-btn"'));
  assert.ok(panelHtml.includes(`staffPin=${encodeURIComponent(STAFF_PIN)}`), 'Launch links must carry staffPin');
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

  // 9. UI badge/button rendering, handleCustomPdfMasteryMessage -> POST /api/student/custom-pdf-mastery, and handler wiring
  const queuedPanelHtml = renderBookCompilerStudioPanel([executed], {
    customPdfOutbox: [{ studentId: 'queued-1', jobId: created.jobId, chapterId, scorePct: 80, wmTapHits: 2 }],
  });
  assert.ok(queuedPanelHtml.includes('id="studio-book-outbox-badge"'));
  assert.ok(queuedPanelHtml.includes('data-custom-pdf-outbox-count="1"'));
  assert.ok(queuedPanelHtml.includes('Custom Book Mastery Queued: 1'));
  assert.ok(queuedPanelHtml.includes('id="studio-book-sync-mastery-btn"'));
  assert.ok(queuedPanelHtml.includes('Sync Custom Book Mastery'));

  const ignoredMsgRes = await handleCustomPdfMasteryMessage({ type: 'unrelated:event' }, syncState, address, fetch);
  assert.equal(ignoredMsgRes.handled, false);

  const msgStudentId = 'student-custom-msg-3';
  const msgSyncState = {};
  const msgRes = await handleCustomPdfMasteryMessage(
    {
      type: 'aasha:custom_pdf_mastery',
      studentId: msgStudentId,
      jobId: created.jobId,
      chapterId,
      scorePct: 88,
      wmTapHits: 2,
    },
    msgSyncState,
    address,
    fetch
  );
  assert.equal(msgRes.handled, true);
  assert.equal(msgRes.ok, true);
  assert.equal(msgRes.syncedCount, 1);
  assert.equal(msgRes.remainingCount, 0);

  const msgGetRes = await fetch(
    `${address}/api/student/custom-pdf-mastery/${encodeURIComponent(msgStudentId)}`
  );
  assert.equal(msgGetRes.status, 200);
  const msgGetData = await msgGetRes.json();
  assert.equal(msgGetData.entries[0].jobId, created.jobId);
  assert.equal(msgGetData.entries[0].scorePct, 88);
  assert.equal(msgGetData.entries[0].wmTapHits, 2);

  // Wire #studio-book-sync-mastery-btn & idempotent globalThis message listener
  const makeMockBtn = () => {
    const listeners = {};
    return {
      listeners,
      addEventListener: (ev, fn) => {
        listeners[ev] = listeners[ev] || [];
        listeners[ev].push(fn);
      },
    };
  };
  const mockCompileBtn = makeMockBtn();
  const mockSyncBtn = makeMockBtn();
  const mockBadgeEl = {
    textContent: 'Custom Book Mastery Queued: 1',
    attributes: { 'data-custom-pdf-outbox-count': '1' },
    setAttribute(k, v) {
      this.attributes[k] = String(v);
    },
  };
  const mockStatusEl = { textContent: '' };
  const mockStudioRoot = {
    querySelector: (sel) => {
      if (sel === '#studio-book-compile-btn') return mockCompileBtn;
      if (sel === '#studio-book-sync-mastery-btn') return mockSyncBtn;
      if (sel === '#studio-book-outbox-badge') return mockBadgeEl;
      if (sel === '#studio-book-status') return mockStatusEl;
      return null;
    },
  };
  const wiredSyncState = {
    customPdfOutbox: [
      {
        studentId: 'student-custom-btn-4',
        jobId: created.jobId,
        chapterId,
        scorePct: 90,
        wmTapHits: 3,
      },
    ],
  };
  const capturedGlobalListeners = [];
  const origAddEventListener = globalThis.addEventListener;
  globalThis.addEventListener = (ev, fn) => {
    if (ev === 'message') capturedGlobalListeners.push(fn);
  };
  try {
    assert.equal(wireBookCompilerStudioHandlers(mockStudioRoot, address, fetch, null, wiredSyncState), true);
    assert.equal(mockStudioRoot._aashaCustomPdfMsgWired, true);
    assert.equal(capturedGlobalListeners.length, 1);

    // Second call must not attach duplicate globalThis message listener
    assert.equal(wireBookCompilerStudioHandlers(mockStudioRoot, address, fetch, null, wiredSyncState), true);
    assert.equal(capturedGlobalListeners.length, 1);
  } finally {
    globalThis.addEventListener = origAddEventListener;
  }

  // Trigger #studio-book-sync-mastery-btn click
  assert.equal(mockSyncBtn.listeners.click.length, 1);
  await mockSyncBtn.listeners.click[0]();
  assert.equal(wiredSyncState.customPdfOutbox.length, 0);
  assert.equal(mockBadgeEl.attributes['data-custom-pdf-outbox-count'], '0');
  assert.equal(mockBadgeEl.textContent, 'Custom Book Mastery Queued: 0');
  assert.ok(mockStatusEl.textContent.includes('Synced 1'));

  const btnGetRes = await fetch(`${address}/api/student/custom-pdf-mastery/student-custom-btn-4`);
  assert.equal(btnGetRes.status, 200);
  const btnGetData = await btnGetRes.json();
  assert.equal(btnGetData.entries[0].scorePct, 90);

  // Trigger globalThis message listener
  await capturedGlobalListeners[0]({
    data: {
      type: 'aasha:custom_pdf_mastery',
      studentId: 'student-custom-ev-5',
      jobId: created.jobId,
      chapterId,
      scorePct: 95,
      wmTapHits: 5,
    },
  });
  assert.equal(mockBadgeEl.attributes['data-custom-pdf-outbox-count'], '0');
  assert.equal(mockBadgeEl.textContent, 'Custom Book Mastery Queued: 0');
  assert.ok(mockStatusEl.textContent.includes('synced'));

  const evGetRes = await fetch(`${address}/api/student/custom-pdf-mastery/student-custom-ev-5`);
  assert.equal(evGetRes.status, 200);
  const evGetData = await evGetRes.json();
  assert.equal(evGetData.entries[0].scorePct, 95);
  assert.equal(evGetData.entries[0].wmTapHits, 5);


  // 10. Verify custom-pdf-mastery export-pack, tampered SHA-256 rejection, and import-pack roundtrip
  const exportPackRes = await fetch(
    `${address}/api/student/custom-pdf-mastery/export-pack?centerId=CENTER-UP-GN-01`
  );
  assert.equal(exportPackRes.status, 200);
  const exportedPack = await exportPackRes.json();
  assert.equal(exportedPack.schema_version, 'aasha.custom_pdf_mastery.pack.v1');
  assert.equal(exportedPack.center_id, 'CENTER-UP-GN-01');
  assert.ok(exportedPack.total_entries >= 4);
  assert.ok(exportedPack.unique_students >= 4);
  assert.ok(exportedPack.avg_score_pct > 0);
  assert.ok(exportedPack.total_wm_tap_hits > 0);
  assert.ok(exportedPack.total_coins_awarded > 0);
  assert.ok(exportedPack.exported_at_utc);
  assert.match(exportedPack.pack_sha256, /^[a-f0-9]{64}$/);

  const tamperedPack = { ...exportedPack, avg_score_pct: 12.34 };
  const tamperedRes = await fetch(`${address}/api/student/custom-pdf-mastery/import-pack`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(tamperedPack),
  });
  assert.equal(tamperedRes.status, 400);
  const tamperedData = await tamperedRes.json();
  assert.equal(tamperedData.error, 'INVALID_CUSTOM_PDF_PACK_SHA256');

  const dedupImportRes = await fetch(`${address}/api/student/custom-pdf-mastery/import-pack`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(exportedPack),
  });
  assert.equal(dedupImportRes.status, 200);
  const dedupImportData = await dedupImportRes.json();
  assert.equal(dedupImportData.status, 'ok');
  assert.equal(dedupImportData.imported, 0);
  assert.equal(dedupImportData.verified_sha256, exportedPack.pack_sha256);

  const importStudentId = `student-custom-import-10-${Date.now()}`;
  const newEntry = {
    studentId: importStudentId,
    jobId: created.jobId,
    chapterId,
    scorePct: 92,
    wmTapHits: 4,
    coinsAwarded: 15,
    createdAt: new Date().toISOString(),
  };
  const newCanonical = {
    schema_version: 'aasha.custom_pdf_mastery.pack.v1',
    center_id: 'CENTER-UP-GN-01',
    total_entries: 1,
    avg_score_pct: 92,
    entries: [newEntry],
  };
  const newPackSha256 = crypto
    .createHash('sha256')
    .update(JSON.stringify(newCanonical), 'utf-8')
    .digest('hex');
  const freshImportRes = await fetch(`${address}/api/student/custom-pdf-mastery/import-pack`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ ...newCanonical, pack_sha256: newPackSha256 }),
  });
  assert.equal(freshImportRes.status, 200);
  const freshImportData = await freshImportRes.json();
  assert.equal(freshImportData.status, 'ok');
  assert.equal(freshImportData.imported, 1);
  assert.equal(freshImportData.verified_sha256, newPackSha256);

  const importedGetRes = await fetch(
    `${address}/api/student/custom-pdf-mastery/${importStudentId}`
  );
  assert.equal(importedGetRes.status, 200);
  const importedGetData = await importedGetRes.json();
  assert.equal(importedGetData.count, 1);
  assert.equal(importedGetData.entries[0].scorePct, 92);
  assert.equal(importedGetData.entries[0].wmTapHits, 4);

  // 11. PWA Studio Cohort Pack UI (#studio-book-export-cohort-btn, #studio-book-import-cohort-input) & exportCustomPdfCohortPack / importCustomPdfCohortPack
  const cohortPanelHtml = renderBookCompilerStudioPanel([executed]);
  assert.ok(cohortPanelHtml.includes('id="studio-book-export-cohort-btn"'));
  assert.ok(cohortPanelHtml.includes('Export Cohort Pack JSON'));
  assert.ok(cohortPanelHtml.includes('id="studio-book-import-cohort-input"'));
  assert.ok(cohortPanelHtml.includes('accept=".json"'));

  const exportedCohort = await exportCustomPdfCohortPack(address, fetch);
  assert.equal(exportedCohort.ok, true);
  assert.ok(exportedCohort.pack);
  assert.equal(exportedCohort.pack.schemaVersion, 'aasha.custom.pdf.cohort.pack.v1');
  assert.match(exportedCohort.pack.pack_sha256, /^[a-f0-9]{64}$/);
  assert.ok(Array.isArray(exportedCohort.pack.compiledJobs) && exportedCohort.pack.compiledJobs.length >= 2);
  assert.ok(Array.isArray(exportedCohort.pack.customPdfMastery) && exportedCohort.pack.customPdfMastery.length >= 4);

  const tamperedCohort = { ...exportedCohort.pack, centerId: 'TAMPERED-CENTER' };
  const tamperedCohortRes = await importCustomPdfCohortPack(tamperedCohort, address, fetch);
  assert.equal(tamperedCohortRes.ok, false);
  assert.equal(tamperedCohortRes.status, 400);
  assert.equal(tamperedCohortRes.error, 'PACK_SHA256_MISMATCH');

  const validCohortRes = await importCustomPdfCohortPack(exportedCohort.pack, address, fetch);
  assert.equal(validCohortRes.ok, true);
  assert.equal(validCohortRes.status, 200);
  assert.equal(validCohortRes.verifiedSha256, exportedCohort.pack.pack_sha256);
  assert.ok(validCohortRes.importedJobs >= 2);

  // Wire #studio-book-export-cohort-btn & #studio-book-import-cohort-input handlers
  const mockExportBtn = makeMockBtn();
  const mockImportInput = makeMockBtn();
  const mockCohortStatusEl = { textContent: '' };
  const mockCohortHostEl = { innerHTML: '' };
  const mockCohortRoot = {
    querySelector: (sel) => {
      if (sel === '#studio-book-compile-btn') return makeMockBtn();
      if (sel === '#studio-book-export-cohort-btn') return mockExportBtn;
      if (sel === '#studio-book-import-cohort-input') return mockImportInput;
      if (sel === '#studio-book-status') return mockCohortStatusEl;
      if (sel === '#studio-book-compiler-host') return mockCohortHostEl;
      return null;
    },
  };
  assert.equal(wireBookCompilerStudioHandlers(mockCohortRoot, address, fetch, null, {}), true);
  assert.equal(mockExportBtn.listeners.click.length, 1);
  assert.equal(mockImportInput.listeners.change.length, 1);

  await mockExportBtn.listeners.click[0]();
  assert.ok(mockCohortStatusEl.textContent.includes('Exported cohort pack JSON'));

  await mockImportInput.listeners.change[0]({
    target: {
      files: [
        {
          name: 'cohort-pack.json',
          text: async () => JSON.stringify(exportedCohort.pack),
        },
      ],
    },
  });
  assert.ok(mockCohortStatusEl.textContent.includes('Imported cohort pack:'));
  assert.ok(mockCohortHostEl.innerHTML.includes('id="studio-book-compiler-panel"'));

  // 12. G80 QR / LAN Pack Share API list route & PWA Studio QR/LAN Share UI
  assert.ok(cohortPanelHtml.includes('id="studio-book-lan-share-btn"'));
  assert.ok(cohortPanelHtml.includes('Share QR / LAN Pack'));
  assert.ok(cohortPanelHtml.includes('id="studio-book-lan-share-card"'));

  const directShare = await createStudioLanPackShare({}, address);
  assert.equal(directShare.ok, true);
  assert.match(directShare.shareId, /^LANSHARE-/);
  assert.ok(directShare.lanUrl.includes(encodeURIComponent(directShare.shareId)));
  assert.ok(directShare.qrSvgDataUri.startsWith('data:image/svg+xml;utf8,'));
  assert.equal(directShare.packSha256, exportedCohort.pack.pack_sha256);
  assert.equal(directShare.moduleCount, exportedCohort.pack.compiledJobs.length);

  const mockLanShareBtn = makeMockBtn();
  const mockLanShareCard = { innerHTML: '' };
  const mockLanStatusEl = { textContent: '' };
  const mockLanRoot = {
    querySelector: (sel) => {
      if (sel === '#studio-book-compile-btn') return makeMockBtn();
      if (sel === '#studio-book-lan-share-btn') return mockLanShareBtn;
      if (sel === '#studio-book-lan-share-card') return mockLanShareCard;
      if (sel === '#studio-book-status') return mockLanStatusEl;
      return null;
    },
  };
  assert.equal(wireBookCompilerStudioHandlers(mockLanRoot, address, fetch, null, {}), true);
  assert.equal(mockLanShareBtn.listeners.click.length, 1);

  await mockLanShareBtn.listeners.click[0]();
  assert.ok(mockLanStatusEl.textContent.includes('LAN Pack share ready (LANSHARE-'));
  assert.ok(mockLanShareCard.innerHTML.includes('<img src="data:image/svg+xml;utf8,'));
  assert.ok(mockLanShareCard.innerHTML.includes('LANSHARE-'));
  assert.ok(mockLanShareCard.innerHTML.includes('/api/sync/export-custom-pdf-cohort-pack?shareId='));

  const listSharesRes = await fetch(`${address}/api/studio/lan-pack-shares`);
  assert.equal(listSharesRes.status, 200);
  const listSharesData = await listSharesRes.json();
  assert.equal(listSharesData.status, 'ok');
  assert.equal(listSharesData.count, listSharesData.shares.length);
  assert.ok(listSharesData.count >= 2);
  assert.equal(listSharesData.shares[0].within20MiBChildCap, true);
  assert.ok(listSharesData.shares.some((s) => s.shareId === directShare.shareId));

  // 13. ?chapter=arena / ?chapter=learn / ?chapter=0 / ?type=learn & GET /api/studio/pdf-compile-job/:jobId/index
  const arenaRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html?chapter=arena&staffPin=${encodeURIComponent(STAFF_PIN)}`
  );
  assert.equal(arenaRes.status, 200);
  const arenaHtml = await arenaRes.text();
  assert.ok(arenaHtml.includes('<html') || arenaHtml.includes('<!DOCTYPE html'));

  const learnRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html?chapter=learn&staffPin=${encodeURIComponent(STAFF_PIN)}`
  );
  assert.equal(learnRes.status, 200);
  const learnHtml = await learnRes.text();
  assert.ok(learnHtml.includes('<html') || learnHtml.includes('<!DOCTYPE html'));

  const ch1LearnRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html?chapter=1&type=learn&staffPin=${encodeURIComponent(STAFF_PIN)}`
  );
  assert.equal(ch1LearnRes.status, 200);

  const ch0Res = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html?chapter=0&staffPin=${encodeURIComponent(STAFF_PIN)}`
  );
  assert.equal(ch0Res.status, 400);
  const ch0Data = await ch0Res.json();
  assert.equal(ch0Data.error, 'Invalid chapter index');

  const chNegRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/html?chapter=-1&staffPin=${encodeURIComponent(STAFF_PIN)}`
  );
  assert.equal(chNegRes.status, 400);

  const indexRes = await fetch(
    `${address}/api/studio/pdf-compile-job/${encodeURIComponent(created.jobId)}/index`
  );
  assert.equal(indexRes.status, 200);
  const indexData = await indexRes.json();
  assert.equal(indexData.status, 'ok');
  assert.equal(indexData.jobId, created.jobId);
  assert.ok(indexData.chaptersCompiled >= 1);
  assert.equal(indexData.under20MiB, true);
  assert.equal(indexData.zeroExternalUrls, true);
  assert.ok(Array.isArray(indexData.chapters) && indexData.chapters.length >= 1);
  assert.match(indexData.indexSha256, /^[a-f0-9]{64}$/);

  const missingIndexRes = await fetch(
    `${address}/api/studio/pdf-compile-job/NONEXISTENT-JOB-ID/index`
  );
  assert.equal(missingIndexRes.status, 404);

  // 14. Batch PDF benchmark GET route, fetchStudioBookIndex, and Book Index Inspector UI
  const benchPostRes = await fetch(`${address}/api/studio/batch-pdf-benchmark`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      centerId: 'CENTER-UP-GN-01',
      totalPdfs: 4,
      passedPdfs: 4,
      maxChildHtmlBytes: 185000,
      avgCompileMs: 420,
      zeroExternalUrls: true,
    }),
  });
  assert.equal(benchPostRes.status, 200);
  const benchGetRes = await fetch(`${address}/api/studio/batch-benchmarks`);
  assert.equal(benchGetRes.status, 200);
  const benchGetData = await benchGetRes.json();
  assert.equal(benchGetData.status, 'ok');
  assert.ok(benchGetData.count >= 1);
  assert.equal(benchGetData.benchmarks[0].within20MiBChildCap, true);
  assert.equal(benchGetData.benchmarks[0].zeroExternalUrls, true);

  const idxClientRes = await fetchStudioBookIndex(created.jobId, address);
  assert.equal(idxClientRes.ok, true);
  assert.ok(idxClientRes.index.chaptersCompiled >= 1);

  const studioIndexPanelHtml = renderBookCompilerStudioPanel([
    {
      ...created,
      modules: idxClientRes.index.chapters,
      chaptersCompiled: idxClientRes.index.chaptersCompiled,
    },
  ]);
  assert.ok(studioIndexPanelHtml.includes('studio-book-index-btn'));
  assert.ok(studioIndexPanelHtml.includes('studio-book-index-drawer'));

  // 15. PWA Studio Batch Benchmark client helpers & UI strip
  const recBenchRes = await recordStudioBatchBenchmark(
    {
      centerId: 'CENTER-UP-GN-02',
      totalPdfs: 6,
      passedPdfs: 6,
      maxChildHtmlBytes: 245760,
      avgCompileMs: 390,
      zeroExternalUrls: true,
    },
    address
  );
  assert.equal(recBenchRes.ok, true);
  assert.equal(recBenchRes.benchmark.centerId, 'CENTER-UP-GN-02');
  assert.equal(recBenchRes.benchmark.totalPdfs, 6);
  assert.equal(recBenchRes.benchmark.passedPdfs, 6);
  assert.equal(recBenchRes.benchmark.within20MiBChildCap, true);
  assert.equal(recBenchRes.benchmark.zeroExternalUrls, true);

  const offlineRecRes = await recordStudioBatchBenchmark({ totalPdfs: 1 }, address, null);
  assert.equal(offlineRecRes.ok, false);
  assert.equal(offlineRecRes.offline, true);

  const fetchedBenchRes = await fetchStudioBatchBenchmarks(address);
  assert.equal(fetchedBenchRes.ok, true);
  assert.ok(fetchedBenchRes.count >= 2);
  assert.equal(fetchedBenchRes.benchmarks[0].centerId, 'CENTER-UP-GN-02');
  assert.equal(fetchedBenchRes.benchmarks[0].totalPdfs, 6);
  assert.equal(fetchedBenchRes.benchmarks[0].passedPdfs, 6);
  assert.equal(fetchedBenchRes.benchmarks[0].maxChildHtmlBytes, 245760);
  assert.equal(fetchedBenchRes.benchmarks[0].avgCompileMs, 390);
  assert.equal(fetchedBenchRes.benchmarks[0].within20MiBChildCap, true);
  assert.equal(fetchedBenchRes.benchmarks[0].zeroExternalUrls, true);

  const offlineFetchBenchRes = await fetchStudioBatchBenchmarks(address, null);
  assert.equal(offlineFetchBenchRes.ok, false);
  assert.equal(offlineFetchBenchRes.offline, true);
  assert.deepEqual(offlineFetchBenchRes.benchmarks, []);

  const emptyStudioPanelHtml = renderBookCompilerStudioPanel([]);
  assert.ok(emptyStudioPanelHtml.includes('id="studio-book-refresh-benchmarks-btn"'));
  assert.ok(emptyStudioPanelHtml.includes('id="studio-book-benchmarks-summary"'));

  const benchHandlers = {};
  const mockBenchEls = {
    '#studio-book-compile-btn': { addEventListener: () => {} },
    '#studio-book-refresh-benchmarks-btn': {
      addEventListener: (evt, fn) => {
        benchHandlers[evt] = fn;
      },
    },
    '#studio-book-benchmarks-summary': { innerHTML: '', textContent: '' },
    '#studio-book-status': { textContent: '', innerHTML: '' },
  };
  const mockBenchRoot = {
    querySelector: (sel) => mockBenchEls[sel] || null,
    querySelectorAll: () => [],
  };
  assert.equal(wireBookCompilerStudioHandlers(mockBenchRoot, address, fetch, null, {}), true);
  assert.equal(typeof benchHandlers.click, 'function');
  await benchHandlers.click();
  const summaryHtml = mockBenchEls['#studio-book-benchmarks-summary'].innerHTML;
  assert.ok(summaryHtml.includes('totalPdfs: 6'));
  assert.ok(summaryHtml.includes('passedPdfs: 6'));
  assert.ok(summaryHtml.includes('maxChildHtmlBytes: 245760'));
  assert.ok(summaryHtml.includes('avgCompileMs: 390'));
  assert.ok(summaryHtml.includes('within20MiBChildCap: true'));
  assert.ok(summaryHtml.includes('zeroExternalUrls: true'));
  assert.ok(mockBenchEls['#studio-book-status'].textContent.includes('batch benchmark'));

  // 16. PWA Studio Batch Benchmark JSON export helper, button & click wiring
  const builtExportPayload = buildStudioBatchBenchmarksExportPayload(
    [
      {
        centerId: 'CENTER-UP-GN-01',
        totalPdfs: 4,
        passedPdfs: 4,
        maxChildHtmlBytes: 185000,
        within20MiBChildCap: true,
        zeroExternalUrls: true,
      },
      {
        centerId: 'CENTER-UP-GN-02',
        totalPdfs: 6,
        passedPdfs: 6,
        maxChildHtmlBytes: 245760,
        within20MiBChildCap: true,
        zeroExternalUrls: true,
      },
    ],
    'CENTER-UP-GN-01'
  );
  assert.equal(builtExportPayload.schema_version, 'aasha.studio.batch_benchmarks.v1');
  assert.equal(builtExportPayload.center_id, 'CENTER-UP-GN-01');
  assert.equal(builtExportPayload.benchmarks_count, 2);
  assert.equal(builtExportPayload.all_within_20mib_cap, true);
  assert.equal(builtExportPayload.all_zero_external_urls, true);
  assert.ok(typeof builtExportPayload.exported_at_utc === 'string' && builtExportPayload.exported_at_utc.length > 0);
  assert.equal(builtExportPayload.benchmarks.length, 2);

  const failingExportPayload = buildStudioBatchBenchmarksExportPayload([
    { within20MiBChildCap: false, zeroExternalUrls: true },
  ]);
  assert.equal(failingExportPayload.all_within_20mib_cap, false);
  assert.equal(failingExportPayload.all_zero_external_urls, true);

  assert.ok(emptyStudioPanelHtml.includes('id="studio-book-export-benchmarks-btn"'));

  const exportBenchHandlers = {};
  const mockExportEls = {
    '#studio-book-compile-btn': { addEventListener: () => {} },
    '#studio-book-export-benchmarks-btn': {
      addEventListener: (evt, fn) => {
        exportBenchHandlers[evt] = fn;
      },
    },
    '#studio-book-benchmarks-summary': { innerHTML: '', textContent: '' },
    '#studio-book-status': { textContent: '', innerHTML: '' },
  };
  const mockExportRoot = {
    querySelector: (sel) => mockExportEls[sel] || null,
    querySelectorAll: () => [],
  };
  let exportCallbackResult = null;
  assert.equal(
    wireBookCompilerStudioHandlers(
      mockExportRoot,
      address,
      fetch,
      (res) => {
        exportCallbackResult = res;
      },
      {}
    ),
    true
  );
  assert.equal(typeof exportBenchHandlers.click, 'function');
  await exportBenchHandlers.click();
  assert.ok(exportCallbackResult !== null);
  assert.equal(exportCallbackResult.action, 'export-batch-benchmarks');
  assert.equal(exportCallbackResult.ok, true);
  assert.equal(exportCallbackResult.payload.schema_version, 'aasha.studio.batch_benchmarks.v1');
  assert.equal(exportCallbackResult.payload.center_id, 'CENTER-UP-GN-01');
  assert.ok(exportCallbackResult.payload.benchmarks_count >= 2);
  assert.equal(exportCallbackResult.payload.all_within_20mib_cap, true);
  assert.equal(exportCallbackResult.payload.all_zero_external_urls, true);
  assert.ok(mockExportEls['#studio-book-benchmarks-summary'].innerHTML.includes('Exported Batch Benchmarks JSON'));
  assert.ok(mockExportEls['#studio-book-status'].textContent.includes('aasha_studio_batch_benchmarks_v1.json'));

  // 17. PWA Studio Batch Benchmark recorder helper, button & live click wiring
  const summarizedBench = summarizeStudioJobsForBenchmark(
    [
      {
        executionStatus: 'COMPILED_READY',
        compileMs: 320,
        zeroExternalUrls: true,
        modules: [{ sizeBytes: 12000 }, { size_bytes: 28500 }],
      },
      {
        status: 'QUEUED',
        compileMs: 480,
        totalBytes: 15000,
      },
    ],
    'CENTER-UP-GN-01'
  );
  assert.equal(summarizedBench.centerId, 'CENTER-UP-GN-01');
  assert.equal(summarizedBench.totalPdfs, 2);
  assert.equal(summarizedBench.passedPdfs, 1);
  assert.equal(summarizedBench.maxChildHtmlBytes, 28500);
  assert.equal(summarizedBench.avgCompileMs, 400);
  assert.equal(summarizedBench.zeroExternalUrls, true);

  const defaultSummary = summarizeStudioJobsForBenchmark([
    { status: 'COMPILED_READY', totalBytes: 4200, zeroExternalUrls: false },
  ], '');
  assert.equal(defaultSummary.centerId, 'CENTER-UP-GN-01');
  assert.equal(defaultSummary.passedPdfs, 1);
  assert.equal(defaultSummary.maxChildHtmlBytes, 4200);
  assert.equal(defaultSummary.avgCompileMs, 400);
  assert.equal(defaultSummary.zeroExternalUrls, false);

  assert.ok(emptyStudioPanelHtml.includes('id="studio-book-record-benchmark-btn"'));

  const recordBenchHandlers = {};
  const mockRecordEls = {
    '#studio-book-compile-btn': { addEventListener: () => {} },
    '#studio-book-record-benchmark-btn': {
      addEventListener: (evt, fn) => {
        recordBenchHandlers[evt] = fn;
      },
    },
    '#studio-book-benchmarks-summary': { innerHTML: '', textContent: '' },
    '#studio-book-status': { textContent: '', innerHTML: '' },
  };
  const mockRecordRoot = {
    querySelector: (sel) => mockRecordEls[sel] || null,
    querySelectorAll: () => [],
  };
  let recordCallbackResult = null;
  assert.equal(
    wireBookCompilerStudioHandlers(
      mockRecordRoot,
      address,
      fetch,
      (res) => {
        recordCallbackResult = res;
      },
      {}
    ),
    true
  );
  assert.equal(typeof recordBenchHandlers.click, 'function');
  await recordBenchHandlers.click();
  assert.ok(recordCallbackResult !== null);
  assert.equal(recordCallbackResult.action, 'record-batch-benchmark');
  assert.equal(recordCallbackResult.ok, true);
  assert.ok(recordCallbackResult.benchmark && recordCallbackResult.benchmark.totalPdfs >= 1);
  assert.ok(mockRecordEls['#studio-book-benchmarks-summary'].innerHTML.includes('Recorded Batch Benchmark'));
  assert.ok(mockRecordEls['#studio-book-status'].textContent.includes('Recorded batch benchmark'));

  console.log('✅ Studio Book-to-HTML5 Compile & Serve HTTP Test PASSED (17/17)');
} finally {
  await app.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
