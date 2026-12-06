import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-hitl-sync-replay-'));
process.env.AASHA_DB_PATH = path.join(tmpDir, 'hitl_sync_replay_test.db');

const { buildServer } = await import('../Aasha-AI/server/server.js');
const { buildHitlReviewPayload } = await import('../Aasha-AI/aasha-student-pwa/src/app.js');
const {
  enqueueHitlReview,
  syncPendingHitlReviewsWithServer,
  syncHitlReviewsBatchWithServer,
  verifySignedHitlReviewPack,
  exportHitlReviewPackFromServer,
  importHitlReviewPackToServer,
  enqueueK12TeasTelemetry,
  syncK12TeasTelemetryWithServer,
  verifySignedK12TeasPack,
  exportK12TeasPackFromServer,
  importK12TeasPackToServer,
} = await import('../Aasha-AI/aasha-student-pwa/src/sync.js');

const app = buildServer();
const base = await app.listen({ port: 0, host: '127.0.0.1' });

try {
  // 1. enqueueHitlReview deduplication by chapterId
  const state = {};
  const len1 = enqueueHitlReview(
    state,
    buildHitlReviewPayload('NCERT-G06-MATH-FRACTIONS', 'rev_ananya', 'NEEDS_REVISION', 'First draft')
  );
  assert.equal(len1, 1);

  const len2 = enqueueHitlReview(
    state,
    buildHitlReviewPayload('NCERT-G06-MATH-FRACTIONS', 'rev_ananya', 'APPROVED', 'Updated visuals')
  );
  assert.equal(len2, 1);

  const len3 = enqueueHitlReview(
    state,
    buildHitlReviewPayload('NCERT-G10-SCI-ELECTRICITY', 'rev_ravi', 'APPROVED', 'Circuit verified')
  );
  assert.equal(len3, 2);

  const len4 = enqueueHitlReview(
    state,
    buildHitlReviewPayload('NCERT-G99-DOES-NOT-EXIST', 'rev_ravi', 'APPROVED', 'Unknown chapter')
  );
  assert.equal(len4, 3);

  assert.equal(state.hitlReviewOutbox.length, 3);
  const fracItem = state.hitlReviewOutbox.find((q) => q.chapterId === 'NCERT-G06-MATH-FRACTIONS');
  assert.ok(fracItem);
  assert.equal(fracItem.decision, 'APPROVED');
  assert.equal(fracItem.notes, 'Updated visuals');

  // 2. syncPendingHitlReviewsWithServer offline failure retention
  const offlineFetch = async () => {
    throw new Error('NETWORK_OFFLINE');
  };
  const offlineSync = await syncPendingHitlReviewsWithServer(state, base, offlineFetch);
  assert.equal(offlineSync.ok, false);
  assert.equal(offlineSync.synced, 0);
  assert.equal(offlineSync.failed, 3);
  assert.equal(offlineSync.remaining, 3);
  assert.equal(state.hitlReviewOutbox.length, 3);

  // 3. syncPendingHitlReviewsWithServer partial failure retention
  // Valid chapters flush to POST /api/hitl-arena/:chapterId/review, invalid chapter stays queued
  const partialSync = await syncPendingHitlReviewsWithServer(state, base, fetch);
  assert.equal(partialSync.ok, false);
  assert.equal(partialSync.synced, 2);
  assert.equal(partialSync.failed, 1);
  assert.equal(partialSync.remaining, 1);
  assert.ok(state.lastHitlSyncAt);

  assert.equal(state.hitlReviewOutbox.length, 1);
  assert.equal(state.hitlReviewOutbox[0].chapterId, 'NCERT-G99-DOES-NOT-EXIST');

  const afterPartialRes = await fetch(`${base}/api/hitl-arena/reviews`);
  assert.equal(afterPartialRes.status, 200);
  const afterPartial = await afterPartialRes.json();
  assert.equal(afterPartial.count, 2);
  assert.equal(afterPartial.approvedCount, 2);
  assert.equal(afterPartial.needsRevisionCount, 0);

  // 4. POST /api/hitl-arena/reviews/batch validation (400 on non-array)
  const badBatchRes = await fetch(`${base}/api/hitl-arena/reviews/batch`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reviews: 'not-an-array' }),
  });
  assert.equal(badBatchRes.status, 400);

  // 5. POST /api/hitl-arena/reviews/batch transactional batch upsert (valid + invalid mix)
  const batchPayload = {
    reviews: [
      {
        chapterId: 'NCERT-G06-MATH-FRACTIONS',
        reviewerId: 'rev_ananya',
        decision: 'NEEDS_REVISION',
        notes: 'Batch update: clarify fraction bar',
      },
      {
        chapterId: 'NCERT-G01-MATH-COUNT',
        reviewerId: 'rev_meera',
        decision: 'APPROVED',
        notes: 'Batch approved',
      },
      {
        chapterId: 'NCERT-G02-MATH-PATTERNS',
        reviewerId: 'rev_meera',
        decision: 'PENDING',
        notes: 'Awaiting audio check',
      },
      {
        chapterId: 'NCERT-G99-DOES-NOT-EXIST',
        reviewerId: 'rev_ravi',
        decision: 'APPROVED',
        notes: 'Should fail validation',
      },
    ],
  };

  const batchRes1 = await fetch(`${base}/api/hitl-arena/reviews/batch`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(batchPayload),
  });
  assert.equal(batchRes1.status, 200);
  const batch1 = await batchRes1.json();
  assert.equal(batch1.status, 'ok');
  assert.equal(batch1.synced, 3);
  assert.equal(batch1.failed, 1);
  assert.equal(batch1.results.length, 4);
  assert.equal(batch1.results[0].status, 'ok');
  assert.match(batch1.results[0].reviewSha256, /^[a-f0-9]{64}$/);
  assert.equal(batch1.results[3].status, 'error');
  assert.equal(batch1.results[3].error, 'CHAPTER_NOT_FOUND');

  // Repeat batch call to verify deterministic review_sha256
  const batchRes2 = await fetch(`${base}/api/hitl-arena/reviews/batch`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(batchPayload),
  });
  assert.equal(batchRes2.status, 200);
  const batch2 = await batchRes2.json();
  assert.equal(batch2.results[0].reviewSha256, batch1.results[0].reviewSha256);
  assert.equal(batch2.results[1].reviewSha256, batch1.results[1].reviewSha256);

  // 6. GET /api/hitl-arena/reviews verification
  const finalRevRes = await fetch(`${base}/api/hitl-arena/reviews`);
  assert.equal(finalRevRes.status, 200);
  const finalRev = await finalRevRes.json();
  assert.equal(finalRev.status, 'ok');
  assert.equal(finalRev.count, 4);
  assert.equal(finalRev.approvedCount, 2); // NCERT-G10-SCI-ELECTRICITY + NCERT-G01-MATH-COUNT
  assert.equal(finalRev.needsRevisionCount, 1); // NCERT-G06-MATH-FRACTIONS

  const byId = new Map(finalRev.reviews.map((r) => [r.chapterId, r]));
  assert.equal(byId.get('NCERT-G06-MATH-FRACTIONS').decision, 'NEEDS_REVISION');
  assert.equal(byId.get('NCERT-G06-MATH-FRACTIONS').reviewSha256, batch1.results[0].reviewSha256);
  assert.equal(byId.get('NCERT-G01-MATH-COUNT').decision, 'APPROVED');
  assert.equal(byId.get('NCERT-G02-MATH-PATTERNS').decision, 'PENDING');
  assert.equal(byId.get('NCERT-G10-SCI-ELECTRICITY').decision, 'APPROVED');

  // 7. syncHitlReviewsBatchWithServer partial-failure retention for invalid chapterId
  const partialBatchState = {};
  enqueueHitlReview(
    partialBatchState,
    buildHitlReviewPayload('NCERT-G07-SCI-ELECTRIC', 'rev_ananya', 'APPROVED', 'Batch client valid 1')
  );
  enqueueHitlReview(
    partialBatchState,
    buildHitlReviewPayload('NCERT-G08-MATH-COMPARING-QUANTITIES', 'rev_meera', 'NEEDS_REVISION', 'Batch client valid 2')
  );
  enqueueHitlReview(
    partialBatchState,
    buildHitlReviewPayload('NCERT-G99-DOES-NOT-EXIST', 'rev_ravi', 'APPROVED', 'Invalid chapter retained')
  );
  assert.equal(partialBatchState.hitlReviewOutbox.length, 3);

  const partialBatchRes = await syncHitlReviewsBatchWithServer(partialBatchState, base, fetch);
  assert.equal(partialBatchRes.ok, false);
  assert.equal(partialBatchRes.synced, 2);
  assert.equal(partialBatchRes.failed, 1);
  assert.equal(partialBatchRes.remaining, 1);
  assert.ok(partialBatchState.lastHitlSyncAt);
  assert.equal(partialBatchState.hitlReviewOutbox.length, 1);
  assert.equal(partialBatchState.hitlReviewOutbox[0].chapterId, 'NCERT-G99-DOES-NOT-EXIST');

  // 8. syncHitlReviewsBatchWithServer full batch flush against POST /api/hitl-arena/reviews/batch
  const fullBatchState = {};
  enqueueHitlReview(
    fullBatchState,
    buildHitlReviewPayload('NCERT-G03-MATH-FAIR-SHARE', 'rev_ananya', 'APPROVED', 'Fair share batch flush')
  );
  enqueueHitlReview(
    fullBatchState,
    buildHitlReviewPayload('NCERT-G09-BIO-HEART-3D', 'rev_meera', 'APPROVED', 'Heart 3D batch flush')
  );
  assert.equal(fullBatchState.hitlReviewOutbox.length, 2);

  const fullBatchRes = await syncHitlReviewsBatchWithServer(fullBatchState, base, fetch);
  assert.equal(fullBatchRes.ok, true);
  assert.equal(fullBatchRes.synced, 2);
  assert.equal(fullBatchRes.failed, 0);
  assert.equal(fullBatchRes.remaining, 0);
  assert.equal(fullBatchState.hitlReviewOutbox.length, 0);
  assert.ok(fullBatchState.lastHitlSyncAt);

  const afterBatchFlushRes = await fetch(`${base}/api/hitl-arena/reviews`);
  assert.equal(afterBatchFlushRes.status, 200);
  const afterBatchFlush = await afterBatchFlushRes.json();
  const flushedById = new Map(afterBatchFlush.reviews.map((r) => [r.chapterId, r]));
  assert.equal(flushedById.get('NCERT-G07-SCI-ELECTRIC')?.decision, 'APPROVED');
  assert.equal(flushedById.get('NCERT-G08-MATH-COMPARING-QUANTITIES')?.decision, 'NEEDS_REVISION');
  assert.equal(flushedById.get('NCERT-G03-MATH-FAIR-SHARE')?.decision, 'APPROVED');
  assert.equal(flushedById.get('NCERT-G09-BIO-HEART-3D')?.decision, 'APPROVED');

  // 9. verifySignedHitlReviewPack validation & rejection of malformed/missing pack_sha256
  const validPackCheck = verifySignedHitlReviewPack({
    schema_version: 'aasha.hitl.review.pack.v1',
    pack_sha256: 'a'.repeat(64),
    reviews: [{ chapterId: 'NCERT-G06-MATH-FRACTIONS', decision: 'NEEDS_REVISION' }],
  });
  assert.equal(validPackCheck.valid, true);
  assert.equal(validPackCheck.totalReviews, 1);
  assert.equal(validPackCheck.reason, undefined);

  const missingHashCheck = verifySignedHitlReviewPack({
    schema_version: 'aasha.hitl.review.pack.v1',
    reviews: [],
  });
  assert.equal(missingHashCheck.valid, false);
  assert.ok(missingHashCheck.reason);

  const malformedHashCheck = verifySignedHitlReviewPack({
    schema_version: 'aasha.hitl.review.pack.v1',
    pack_sha256: 'not-a-valid-64-char-sha256',
    reviews: [],
  });
  assert.equal(malformedHashCheck.valid, false);
  assert.ok(malformedHashCheck.reason);

  const wrongSchemaCheck = verifySignedHitlReviewPack({
    schema_version: 'aasha.hitl.review.pack.v0',
    pack_sha256: 'b'.repeat(64),
    reviews: [],
  });
  assert.equal(wrongSchemaCheck.valid, false);
  assert.ok(wrongSchemaCheck.reason);

  const badReviewsCheck = verifySignedHitlReviewPack({
    schema_version: 'aasha.hitl.review.pack.v1',
    pack_sha256: 'c'.repeat(64),
    reviews: 'not-an-array',
  });
  assert.equal(badReviewsCheck.valid, false);
  assert.ok(badReviewsCheck.reason);

  // 10. exportHitlReviewPackFromServer against buildServer()
  const exportedAll = await exportHitlReviewPackFromServer(base, fetch);
  assert.equal(exportedAll.ok, true);
  assert.equal(exportedAll.verification.valid, true);
  assert.equal(exportedAll.pack.schema_version, 'aasha.hitl.review.pack.v1');
  assert.match(exportedAll.pack.pack_sha256, /^[0-9a-f]{64}$/i);
  assert.ok(Array.isArray(exportedAll.pack.reviews));
  assert.equal(exportedAll.verification.totalReviews, exportedAll.pack.reviews.length);
  assert.ok(exportedAll.pack.reviews.length >= 4);

  const exportedApproved = await exportHitlReviewPackFromServer(base, fetch, {
    centerId: 'CENTER-UP-GN-01',
    decision: 'APPROVED',
  });
  assert.equal(exportedApproved.ok, true);
  assert.equal(exportedApproved.verification.valid, true);
  assert.ok(Array.isArray(exportedApproved.pack.reviews));
  assert.ok(exportedApproved.pack.reviews.every((r) => r.decision === 'APPROVED'));


  // 11. importHitlReviewPackToServer client rejection, tamper 400 rejection, and valid fresh-DB import
  const invalidClientRes = await importHitlReviewPackToServer({ schema_version: 'aasha.hitl.review.pack.v1', reviews: [] }, base, fetch);
  assert.equal(invalidClientRes.ok, false);
  assert.equal(invalidClientRes.imported, 0);
  assert.ok(invalidClientRes.reason);

  const tamperedPack = {
    ...exportedAll.pack,
    reviews: exportedAll.pack.reviews.map((r, i) => (i === 0 ? { ...r, notes: 'Tampered offline note' } : r)),
  };
  const tamperRes = await importHitlReviewPackToServer(tamperedPack, base, fetch);
  assert.equal(tamperRes.ok, false);
  assert.equal(tamperRes.status, 400);
  assert.equal(tamperRes.error, 'INVALID_PACK_SHA256');

  const freshDbDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-hitl-import-fresh-'));
  const prevDbEnv = process.env.AASHA_DB_PATH;
  process.env.AASHA_DB_PATH = path.join(freshDbDir, 'fresh.db');
  const freshApp = buildServer();
  const freshBase = await freshApp.listen({ port: 0, host: '127.0.0.1' });
  try {
    const validImportRes = await importHitlReviewPackToServer(exportedAll.pack, freshBase, fetch);
    assert.equal(validImportRes.ok, true);
    assert.equal(validImportRes.status, 200);
    assert.equal(validImportRes.imported, exportedAll.pack.reviews.length);
    assert.equal(validImportRes.verified_sha256, exportedAll.pack.pack_sha256);
  } finally {
    await freshApp.close();
    fs.rmSync(freshDbDir, { recursive: true, force: true });
    process.env.AASHA_DB_PATH = prevDbEnv;
  }

  // 12. enqueueK12TeasTelemetry + syncK12TeasTelemetryWithServer (offline retention, partial failure retention, live flush)
  const teasState = {};
  const teasLen1 = enqueueK12TeasTelemetry(teasState, {
    eventId: 'teas_ev_01',
    chapterId: 'NCERT-G06-MATH-FRACTIONS',
    studentId: 'stu_ananya_01',
    scorePct: 85,
    perseusCorrect: 4,
    perseusTotal: 5,
    hintsUsed: 1,
    elapsedSec: 120,
  });
  assert.equal(teasLen1, 1);

  const teasLen2 = enqueueK12TeasTelemetry(teasState, {
    eventId: 'teas_ev_02',
    chapterId: 'NCERT-G10-SCI-ELECTRICITY',
    studentId: 'stu_ananya_01',
    scorePct: 90,
    perseusCorrect: 9,
    perseusTotal: 10,
    hintsUsed: 0,
    elapsedSec: 95,
  });
  assert.equal(teasLen2, 2);

  const teasLen3 = enqueueK12TeasTelemetry(teasState, {
    eventId: 'teas_ev_bad',
    chapterId: 'NCERT-G99-DOES-NOT-EXIST',
    studentId: 'stu_ananya_01',
    scorePct: 40,
    perseusCorrect: 2,
    perseusTotal: 5,
    hintsUsed: 3,
    elapsedSec: 65,
  });
  assert.equal(teasLen3, 3);
  assert.equal(teasState.k12TeasOutbox.length, 3);
  assert.equal(teasState.k12TeasOutbox[0].eventId, 'teas_ev_01');
  assert.equal(teasState.k12TeasOutbox[0].scorePct, 85);
  assert.ok(teasState.k12TeasOutbox[0].queuedAt);

  // Offline failure retention
  const teasOfflineSync = await syncK12TeasTelemetryWithServer(teasState, base, offlineFetch);
  assert.equal(teasOfflineSync.ok, false);
  assert.equal(teasOfflineSync.synced, 0);
  assert.equal(teasOfflineSync.failed, 3);
  assert.equal(teasOfflineSync.remaining, 3);
  assert.equal(teasState.k12TeasOutbox.length, 3);
  assert.equal(teasState.lastTeasSyncAt, undefined);

  // Partial failure retention against buildServer()
  const teasPartialSync = await syncK12TeasTelemetryWithServer(teasState, base, fetch);
  assert.equal(teasPartialSync.ok, false);
  assert.equal(teasPartialSync.synced, 2);
  assert.equal(teasPartialSync.failed, 1);
  assert.equal(teasPartialSync.remaining, 1);
  assert.ok(teasState.lastTeasSyncAt);
  assert.equal(teasState.k12TeasOutbox.length, 1);
  assert.equal(teasState.k12TeasOutbox[0].chapterId, 'NCERT-G99-DOES-NOT-EXIST');

  // Live flush against buildServer()
  const teasLiveState = {};
  enqueueK12TeasTelemetry(teasLiveState, {
    eventId: 'teas_ev_live_01',
    chapterId: 'NCERT-G07-SCI-ELECTRIC',
    studentId: 'stu_ravi_02',
    scorePct: 100,
    perseusCorrect: 5,
    perseusTotal: 5,
    hintsUsed: 0,
    elapsedSec: 60,
  });
  const teasLiveSync = await syncK12TeasTelemetryWithServer(teasLiveState, base, fetch);
  assert.equal(teasLiveSync.ok, true);
  assert.equal(teasLiveSync.synced, 1);
  assert.equal(teasLiveSync.failed, 0);
  assert.equal(teasLiveSync.remaining, 0);
  assert.equal(teasLiveState.k12TeasOutbox.length, 0);
  assert.ok(teasLiveState.lastTeasSyncAt);

  // 13. verifySignedK12TeasPack validation & rejection of malformed/missing pack_sha256
  const validTeasPackCheck = verifySignedK12TeasPack({
    schema_version: 'aasha.k12.teas.pack.v1',
    pack_sha256: 'a'.repeat(64),
    events: [{ eventId: 'teas_ev_01', chapterId: 'NCERT-G06-MATH-FRACTIONS', scorePct: 85 }],
  });
  assert.equal(validTeasPackCheck.valid, true);
  assert.equal(validTeasPackCheck.totalEvents, 1);
  assert.equal(validTeasPackCheck.reason, undefined);

  const missingTeasHashCheck = verifySignedK12TeasPack({
    schema_version: 'aasha.k12.teas.pack.v1',
    events: [],
  });
  assert.equal(missingTeasHashCheck.valid, false);
  assert.ok(missingTeasHashCheck.reason);

  const malformedTeasHashCheck = verifySignedK12TeasPack({
    schema_version: 'aasha.k12.teas.pack.v1',
    pack_sha256: 'not-a-valid-64-char-sha256',
    events: [],
  });
  assert.equal(malformedTeasHashCheck.valid, false);
  assert.ok(malformedTeasHashCheck.reason);

  const wrongTeasSchemaCheck = verifySignedK12TeasPack({
    schema_version: 'aasha.k12.teas.pack.v0',
    pack_sha256: 'b'.repeat(64),
    events: [],
  });
  assert.equal(wrongTeasSchemaCheck.valid, false);
  assert.ok(wrongTeasSchemaCheck.reason);

  const badTeasEventsCheck = verifySignedK12TeasPack({
    schema_version: 'aasha.k12.teas.pack.v1',
    pack_sha256: 'c'.repeat(64),
    events: 'not-an-array',
  });
  assert.equal(badTeasEventsCheck.valid, false);
  assert.ok(badTeasEventsCheck.reason);

  // 14. exportK12TeasPackFromServer against buildServer()
  const exportedTeasAll = await exportK12TeasPackFromServer(base, fetch);
  assert.equal(exportedTeasAll.ok, true);
  assert.equal(exportedTeasAll.verification.valid, true);
  assert.equal(exportedTeasAll.pack.schema_version, 'aasha.k12.teas.pack.v1');
  assert.match(exportedTeasAll.pack.pack_sha256, /^[0-9a-f]{64}$/i);
  assert.ok(Array.isArray(exportedTeasAll.pack.events));
  assert.equal(exportedTeasAll.verification.totalEvents, exportedTeasAll.pack.events.length);
  assert.ok(exportedTeasAll.pack.events.length >= 3);

  const exportedTeasChapter = await exportK12TeasPackFromServer(base, fetch, {
    centerId: 'CENTER-UP-GN-01',
    chapterId: 'NCERT-G06-MATH-FRACTIONS',
  });
  assert.equal(exportedTeasChapter.ok, true);
  assert.equal(exportedTeasChapter.verification.valid, true);
  assert.ok(Array.isArray(exportedTeasChapter.pack.events));
  assert.ok(exportedTeasChapter.pack.events.every((ev) => ev.chapterId === 'NCERT-G06-MATH-FRACTIONS'));

  // 15. importK12TeasPackToServer client rejection, tamper 400 rejection, and valid fresh-DB import
  const invalidTeasClientRes = await importK12TeasPackToServer(
    { schema_version: 'aasha.k12.teas.pack.v1', events: [] },
    base,
    fetch
  );
  assert.equal(invalidTeasClientRes.ok, false);
  assert.equal(invalidTeasClientRes.imported, 0);
  assert.ok(invalidTeasClientRes.reason);

  const tamperedTeasPack = {
    ...exportedTeasAll.pack,
    events: exportedTeasAll.pack.events.map((ev, i) => (i === 0 ? { ...ev, scorePct: 12 } : ev)),
  };
  const tamperTeasRes = await importK12TeasPackToServer(tamperedTeasPack, base, fetch);
  assert.equal(tamperTeasRes.ok, false);
  assert.equal(tamperTeasRes.status, 400);
  assert.equal(tamperTeasRes.error, 'INVALID_TEAS_PACK_SHA256');

  const freshTeasDbDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-teas-import-fresh-'));
  const prevTeasDbEnv = process.env.AASHA_DB_PATH;
  process.env.AASHA_DB_PATH = path.join(freshTeasDbDir, 'fresh_teas.db');
  const freshTeasApp = buildServer();
  const freshTeasBase = await freshTeasApp.listen({ port: 0, host: '127.0.0.1' });
  try {
    const validTeasImportRes = await importK12TeasPackToServer(exportedTeasAll.pack, freshTeasBase, fetch);
    assert.equal(validTeasImportRes.ok, true);
    assert.equal(validTeasImportRes.status, 200);
    assert.equal(validTeasImportRes.imported, exportedTeasAll.pack.events.length);
    assert.equal(validTeasImportRes.verified_sha256, exportedTeasAll.pack.pack_sha256);
  } finally {
    await freshTeasApp.close();
    fs.rmSync(freshTeasDbDir, { recursive: true, force: true });
    process.env.AASHA_DB_PATH = prevTeasDbEnv;
  }

  console.log('✅ HITL Sync Replay & Batch Upsert HTTP Test PASSED');
} finally {
  await app.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
