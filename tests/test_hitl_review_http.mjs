import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-hitl-review-'));
process.env.AASHA_DB_PATH = path.join(tmpDir, 'hitl_test.db');

const { buildServer } = await import('../Aasha-AI/server/server.js');
const app = buildServer();
const base = await app.listen({ port: 0, host: '127.0.0.1' });

try {
  // 1. Initial GET /api/k12-curriculum defaults to PENDING and null reviewSha256
  const initCurrRes = await fetch(`${base}/api/k12-curriculum`);
  assert.equal(initCurrRes.status, 200);
  const initCurr = await initCurrRes.json();
  assert.equal(initCurr.status, 'ok');
  assert.ok(Array.isArray(initCurr.chapters) && initCurr.chapters.length > 0);
  for (const ch of initCurr.chapters) {
    assert.equal(ch.hitlStatus, 'PENDING');
    assert.equal(ch.reviewSha256, null);
  }

  // 2. Initial GET /api/hitl-arena/reviews is empty
  const initRevRes = await fetch(`${base}/api/hitl-arena/reviews`);
  assert.equal(initRevRes.status, 200);
  const initRev = await initRevRes.json();
  assert.deepEqual(initRev, {
    status: 'ok',
    count: 0,
    approvedCount: 0,
    needsRevisionCount: 0,
    reviews: [],
  });

  // 3. Validation (400) & missing chapter (404)
  const badIdRes = await fetch(`${base}/api/hitl-arena/bad%20id/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reviewerId: 'rev_1', decision: 'APPROVED', notes: 'ok' }),
  });
  assert.equal(badIdRes.status, 400);

  const missingReviewerRes = await fetch(`${base}/api/hitl-arena/NCERT-G06-MATH-FRACTIONS/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reviewerId: '', decision: 'APPROVED', notes: 'ok' }),
  });
  assert.equal(missingReviewerRes.status, 400);

  const badDecisionRes = await fetch(`${base}/api/hitl-arena/NCERT-G06-MATH-FRACTIONS/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reviewerId: 'rev_1', decision: 'REJECTED', notes: 'nope' }),
  });
  assert.equal(badDecisionRes.status, 400);

  const notFoundRes = await fetch(`${base}/api/hitl-arena/NCERT-G99-DOES-NOT-EXIST/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reviewerId: 'rev_1', decision: 'APPROVED', notes: 'ok' }),
  });
  assert.equal(notFoundRes.status, 404);

  // 4. Deterministic SHA-256 & APPROVED review
  const reviewPayload1 = {
    reviewerId: 'reviewer_ananya',
    decision: 'APPROVED',
    notes: 'Bilingual fraction visuals verified',
  };
  const post1Res = await fetch(`${base}/api/hitl-arena/NCERT-G06-MATH-FRACTIONS/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(reviewPayload1),
  });
  assert.equal(post1Res.status, 200);
  const post1 = await post1Res.json();
  assert.equal(post1.status, 'ok');
  assert.equal(post1.chapterId, 'NCERT-G06-MATH-FRACTIONS');
  assert.equal(post1.decision, 'APPROVED');
  assert.match(post1.reviewSha256, /^[a-f0-9]{64}$/);

  const post1RepeatRes = await fetch(`${base}/api/hitl-arena/NCERT-G06-MATH-FRACTIONS/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(reviewPayload1),
  });
  assert.equal(post1RepeatRes.status, 200);
  const post1Repeat = await post1RepeatRes.json();
  assert.equal(post1Repeat.reviewSha256, post1.reviewSha256);

  // 5. NEEDS_REVISION + upsert transition
  const post2Res = await fetch(`${base}/api/hitl-arena/NCERT-G10-SCI-ELECTRICITY/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      reviewerId: 'reviewer_ravi',
      decision: 'NEEDS_REVISION',
      notes: 'Clarify circuit diagram',
    }),
  });
  assert.equal(post2Res.status, 200);
  const post2 = await post2Res.json();
  assert.equal(post2.decision, 'NEEDS_REVISION');

  const post2UpsertRes = await fetch(`${base}/api/hitl-arena/NCERT-G10-SCI-ELECTRICITY/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      reviewerId: 'reviewer_ravi',
      decision: 'APPROVED',
      notes: 'Circuit diagram fixed',
    }),
  });
  assert.equal(post2UpsertRes.status, 200);
  const post2Upsert = await post2UpsertRes.json();
  assert.notEqual(post2Upsert.reviewSha256, post2.reviewSha256);

  const post3Res = await fetch(`${base}/api/hitl-arena/NCERT-G01-MATH-COUNT/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      reviewerId: 'reviewer_meera',
      decision: 'NEEDS_REVISION',
      notes: 'Add audio prompt',
    }),
  });
  assert.equal(post3Res.status, 200);

  // 6. GET /api/hitl-arena/reviews counts and records
  const revListRes = await fetch(`${base}/api/hitl-arena/reviews`);
  assert.equal(revListRes.status, 200);
  const revList = await revListRes.json();
  assert.equal(revList.status, 'ok');
  assert.equal(revList.count, 3);
  assert.equal(revList.approvedCount, 2);
  assert.equal(revList.needsRevisionCount, 1);
  assert.equal(revList.reviews.length, 3);

  // 7. Enriched GET /api/k12-curriculum
  const currRes = await fetch(`${base}/api/k12-curriculum`);
  assert.equal(currRes.status, 200);
  const curr = await currRes.json();
  const byId = new Map(curr.chapters.map((c) => [c.chapter_id, c]));
  assert.equal(byId.get('NCERT-G06-MATH-FRACTIONS').hitlStatus, 'APPROVED');
  assert.equal(byId.get('NCERT-G06-MATH-FRACTIONS').reviewSha256, post1.reviewSha256);
  assert.equal(byId.get('NCERT-G10-SCI-ELECTRICITY').hitlStatus, 'APPROVED');
  assert.equal(byId.get('NCERT-G10-SCI-ELECTRICITY').reviewSha256, post2Upsert.reviewSha256);
  assert.equal(byId.get('NCERT-G01-MATH-COUNT').hitlStatus, 'NEEDS_REVISION');
  assert.equal(byId.get('NCERT-G02-MATH-PATTERNS').hitlStatus, 'PENDING');
  assert.equal(byId.get('NCERT-G02-MATH-PATTERNS').reviewSha256, null);

  console.log('✅ HITL Arena Review & Sign-off HTTP Test PASSED');
} finally {
  await app.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
