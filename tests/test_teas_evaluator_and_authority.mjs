import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  TEAS_EVALUATION_VERSION,
  validateQuestionContract,
  evaluateAttemptWithAnswerKey,
  computeTeasMastery,
  computeFourDimensionProfile,
} from '../Aasha-AI/server/teas_evaluator.mjs';
import { syncNowWithServer, redeemWithServer } from '../Aasha-AI/aasha-student-pwa/src/sync.js';
import {
  handleChapterSessionProgressMessage,
  handleChapterMasteryMessage,
  renderChapterPlayerModal,
  renderLearnCatalogue,
  renderHomeDashboard,
  OFFLINE_CHAPTER_CATALOGUE,
} from '../Aasha-AI/aasha-student-pwa/src/app.js';

// 1. Canonical M = 0.6 * H + 0.4 * R unit tests
const m1 = computeTeasMastery([40, 50, 80, 90, 100]);
assert.equal(m1.H, 45);
assert.equal(m1.R, 90);
assert.equal(m1.M, 63);
assert.equal(m1.passed, true);

const m2 = computeTeasMastery([40, 40, 40, 80, 80, 80]);
assert.equal(m2.H, 40);
assert.equal(m2.R, 80);
assert.equal(m2.M, 56);
assert.equal(m2.passed, false);

// 1b. 4-Dimension separation: Engagement vs Performance vs Understanding vs Mastery
const singleAttemptDims = computeFourDimensionProfile([
  { score: 100, hint_used: 0, time_spent: 18, evaluation_result: 'CORRECT' },
]);
assert.equal(singleAttemptDims.engagement.participated, true);
assert.equal(singleAttemptDims.engagement.attempts_count, 1);
assert.equal(singleAttemptDims.performance.avg_score_pct, 100);
assert.equal(singleAttemptDims.understanding.independent_correct_count, 1);
assert.equal(singleAttemptDims.understanding.understanding_pct, 100);
assert.equal(singleAttemptDims.mastery.passed, true);
assert.equal(singleAttemptDims.mastery.sufficient_evidence, false, 'Single attempt must not certify mastery');
assert.equal(singleAttemptDims.mastery.certified, false);

const hintedDims = computeFourDimensionProfile([
  { score: 100, hint_used: 1, time_spent: 20, evaluation_result: 'CORRECT' },
  { score: 100, hint_used: 1, time_spent: 25, evaluation_result: 'CORRECT' },
]);
assert.equal(hintedDims.engagement.hints_used_count, 2);
assert.equal(hintedDims.performance.correct_count, 2);
assert.equal(hintedDims.understanding.independent_correct_count, 0, 'Hint-assisted answers must not count as independent understanding');
assert.equal(hintedDims.understanding.understanding_pct, 0);
assert.equal(hintedDims.mastery.sufficient_evidence, true);
assert.equal(hintedDims.mastery.certified, true);

// 2. Answer-key validation (must fail on missing or ambiguous answer, never default to option 0)
const missingKey = validateQuestionContract({
  options: [{ t: 'A' }, { t: 'B' }, { t: 'C' }],
});
assert.equal(missingKey.valid, false);
assert.equal(missingKey.error, 'MISSING_CORRECT_ANSWER');

const ambiguousKey = validateQuestionContract({
  options: [
    { t: 'A', c: true },
    { t: 'B', c: true },
    { t: 'C', c: false },
  ],
});
assert.equal(ambiguousKey.valid, false);
assert.equal(ambiguousKey.error, 'AMBIGUOUS_CORRECT_ANSWER');

const validQ = {
  question_id: 'q_frac_1',
  options: [
    { t: '3/4', c: true, m: '' },
    { t: '4/3', c: false, misconception_id: 'NUM_DEN_SWAP', m: 'Numerator and denominator swapped' },
    { t: '1/4', c: false, m: 'Counted unshaded part' },
  ],
};
const evalWrong = evaluateAttemptWithAnswerKey({ question: validQ, selectedResponse: '4/3' });
assert.equal(evalWrong.valid, true);
assert.equal(evalWrong.isCorrect, false);
assert.equal(evalWrong.scorePct, 0);
assert.equal(evalWrong.misconceptionId, 'NUM_DEN_SWAP');

const evalRight = evaluateAttemptWithAnswerKey({ question: validQ, selectedResponse: '3/4' });
assert.equal(evalRight.valid, true);
assert.equal(evalRight.isCorrect, true);
assert.equal(evalRight.scorePct, 100);

// 3. Live Fastify HTTP integration + server-authoritative syncNowWithServer
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-teas-eval-'));
process.env.AASHA_DB_PATH = path.join(tmpDir, 'teas_test.db');
const { buildServer } = await import('../Aasha-AI/server/server.js');
const app = buildServer();
const baseUrl = await app.listen({ port: 0, host: '127.0.0.1' });

try {
  // Reject invalid question contract
  const badRes = await fetch(`${baseUrl}/api/sync/quiz-results`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      studentId: 'stu_teas_01',
      events: [{ id: 'ev_bad', chapterId: 'CH_FRAC', question: { options: [{ t: 'A' }, { t: 'B' }] }, selected_response: 'A' }],
    }),
  });
  assert.equal(badRes.status, 400);
  const badJson = await badRes.json();
  assert.equal(badJson.error, 'INVALID_QUESTION_CONTRACT');

  // Client with inflated coins syncs valid attempt -> server sets authoritative balance & computes M
  const pwaState = {
    studentId: 'stu_teas_01',
    coins: 9999, // tampered client balance
    progress: {},
    syncOutbox: [
      {
        id: 'ev_good_1',
        chapterId: 'CH_FRAC',
        tln_id: 'CH_FRAC:v1',
        nodeId: 'N1',
        question_id: 'q_frac_1',
        question: validQ,
        selected_response: '3/4',
        hint_used: false,
        time_spent: 12.5,
      },
      {
        id: 'ev_good_2',
        chapterId: 'CH_FRAC',
        tln_id: 'CH_FRAC:v1',
        nodeId: 'N2',
        question_id: 'q_frac_1',
        question: validQ,
        selected_response: '3/4',
        hint_used: true,
        time_spent: 15.0,
      },
    ],
  };

  const syncRes = await syncNowWithServer(pwaState, baseUrl);
  assert.equal(syncRes.ok, true);
  assert.equal(syncRes.synced, 2);
  assert.equal(pwaState.coins, 100, 'Server-authoritative balance must override inflated client coins');
  assert.equal(pwaState.progress.CH_FRAC.provisional, false);
  assert.equal(pwaState.progress.CH_FRAC.certificationAuthority, 'TEAS_SERVER');
  assert.equal(pwaState.progress.CH_FRAC.scorePct, 100);
  assert.ok(pwaState.teasDimensions, 'syncNowWithServer must hydrate 4-dimension TEAS profile');
  assert.equal(pwaState.teasDimensions.authority, 'TEAS_SERVER');
  assert.equal(pwaState.teasDimensions.engagement.attempts_count, 2);
  assert.equal(pwaState.teasDimensions.understanding.independent_correct_count, 1);
  const homeWithDims = renderHomeDashboard(pwaState);
  assert.ok(homeWithDims.includes('id="teas-four-dimensions-card"'), 'Home dashboard must render 4-dimension TEAS card');
  assert.ok(homeWithDims.includes('data-authority="TEAS_SERVER"'), 'Home dashboard 4-dimension card must show TEAS_SERVER authority');
  assert.ok(homeWithDims.includes('data-teas-dim="understanding"'), 'Home dashboard must show separate Understanding dimension');

  // Replay / additional event on same chapter must NOT mint duplicate chapter coins
  const replayRes = await fetch(`${baseUrl}/api/sync/quiz-results`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      studentId: 'stu_teas_01',
      events: [{ id: 'ev_good_3', chapterId: 'CH_FRAC', nodeId: 'N3', score: 90, hint_used: false, time_spent: 10 }],
    }),
  });
  assert.equal(replayRes.status, 200);
  const replayJson = await replayRes.json();
  assert.equal(replayJson.coinsAwarded, 0, 'Must not mint duplicate coins for already-rewarded chapter');
  assert.equal(replayJson.balance, 100);

  const teasRes = await fetch(`${baseUrl}/api/student/stu_teas_01/teas-mastery`);
  assert.equal(teasRes.status, 200);
  const teasJson = await teasRes.json();
  assert.equal(teasJson.teas_evaluation_version, TEAS_EVALUATION_VERSION);
  assert.equal(teasJson.formula, 'M = 0.6 * H + 0.4 * R');
  assert.equal(teasJson.chapters.length, 1);
  assert.equal(teasJson.chapters[0].chapterId, 'CH_FRAC');
  assert.equal(teasJson.chapters[0].count, 3);

  // Verify 4-dimension separation returned by GET /api/student/:id/teas-mastery
  assert.ok(teasJson.dimensions, 'Overall 4-dimension profile must be present');
  assert.equal(teasJson.dimensions.engagement.attempts_count, 3);
  assert.equal(teasJson.dimensions.engagement.hints_used_count, 1);
  assert.equal(teasJson.dimensions.engagement.total_time_spent_sec, 37.5);
  assert.equal(teasJson.dimensions.performance.correct_count, 3);
  assert.equal(teasJson.dimensions.understanding.independent_correct_count, 2);
  assert.equal(teasJson.dimensions.mastery.sufficient_evidence, true);
  assert.equal(teasJson.dimensions.mastery.certified, true);
  assert.equal(teasJson.chapters[0].dimensions.understanding.independent_correct_count, 2);

  
  // 3b. Idempotent server-verified store redemption (100 coins -> redeem 50 twice with same redemptionId -> 50)
  const r1 = await redeemWithServer(pwaState, 'item_pencil_pack', '1080', 'RED-IDEMP-001', baseUrl);
  assert.equal(r1.ok, true);
  assert.equal(r1.serverVerified, true);
  assert.equal(r1.balance, 50);
  assert.equal(pwaState.coins, 50);

  const r2 = await redeemWithServer(pwaState, 'item_pencil_pack', '1080', 'RED-IDEMP-001', baseUrl);
  assert.equal(r2.ok, true);
  assert.equal(r2.idempotent, true);
  assert.equal(r2.balance, 50, 'Duplicate redemptionId must NOT double-debit coins');

  const badPinRes = await redeemWithServer(pwaState, 'item_pencil_pack', '9999', 'RED-BAD-PIN', baseUrl);
  assert.equal(badPinRes.ok, false);
  assert.equal(badPinRes.serverRejected, true);
  assert.equal(badPinRes.error, 'INVALID_STAFF_PIN');

// 4. Mid-chapter session resume (nIdx/sIdx) + bookmark cleanup on mastery pass
const resumeState = { studentId: 'stu_resume_01', coins: 100, progress: {}, syncOutbox: [] };
const progRes = handleChapterSessionProgressMessage(resumeState, {
  type: 'TEAS_SESSION_PROGRESS',
  chapterId: OFFLINE_CHAPTER_CATALOGUE[0].id,
  mode: 'learn',
  nIdx: 2,
  sIdx: 1,
});
assert.equal(progRes.handled, true);
assert.equal(progRes.bookmark.nIdx, 2);
assert.equal(progRes.bookmark.sIdx, 1);

const resumedModal = renderChapterPlayerModal(OFFLINE_CHAPTER_CATALOGUE[0].id, 'learn', resumeState);
assert.ok(resumedModal.includes('#resume=2:1'), 'Modal iframe must include #resume=2:1 hash');
assert.ok(resumedModal.includes('Resuming Node 3, Step 2'), 'Modal header must show resume pill');

const learnHtml = renderLearnCatalogue(resumeState);
assert.ok(learnHtml.includes('Resume Node 3, Step 2'), 'Learn catalogue must show resume indicator');

const homeHtml = renderHomeDashboard(resumeState);
assert.ok(homeHtml.includes('Resume Node 3, Step 2'), 'Home dashboard must prioritize bookmarked chapter with resume label');

// Completing chapter clears session bookmark
handleChapterMasteryMessage(resumeState, {
  type: 'TEAS_CHAPTER_MASTERY',
  chapterId: OFFLINE_CHAPTER_CATALOGUE[0].id,
  score: 90,
});
assert.equal(resumeState.sessionBookmarks[OFFLINE_CHAPTER_CATALOGUE[0].id], undefined, 'Completed chapter must clear mid-chapter bookmark');

// 5. Teacher HITL Governance Gate (requireTeacherApproval, NEEDS_REVISION -> 409, APPROVED -> 200 DEPLOYED)
const repoRootDir = path.resolve(process.cwd());
const hitlTmpFile = 'TMP_GOV_TEST_Arena.html';
const hitlTmpPath = path.join(repoRootDir, 'HITL_REVIEW_QUEUE', hitlTmpFile);
const verifiedTmpPath = path.join(repoRootDir, 'dist', 'verified_offline_modules', hitlTmpFile);
fs.mkdirSync(path.dirname(hitlTmpPath), { recursive: true });
fs.writeFileSync(hitlTmpPath, '<!doctype html><html><body><h1>Gov Test</h1></body></html>', 'utf-8');
try {
  const { createRequire } = await import('node:module');
  const require = createRequire(import.meta.url);
  const Database = require('../Aasha-AI/server/node_modules/better-sqlite3');
  const testDb = new Database(process.env.AASHA_DB_PATH);
  try {
    // 5a. Missing review with requireTeacherApproval: true -> 409
    const missRes = await fetch(`${baseUrl}/api/verified-modules/promote`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: hitlTmpFile, requireTeacherApproval: true }),
    });
    assert.equal(missRes.status, 409);
    const missJson = await missRes.json();
    assert.equal(missJson.error, 'TEACHER_APPROVAL_REQUIRED');
    assert.equal(missJson.decision, 'MISSING_REVIEW');

    // 5b. NEEDS_REVISION review -> 409
    testDb.prepare(`
      INSERT INTO hitl_chapter_reviews (chapter_id, reviewer_id, decision, notes, review_sha256, reviewed_at)
      VALUES (?, ?, ?, ?, ?, ?)
    `).run('TMP_GOV_TEST', 'teacher_01', 'NEEDS_REVISION', 'Fix step 2', 'sha_rev_1', new Date().toISOString());

    const revRes = await fetch(`${baseUrl}/api/verified-modules/promote`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: hitlTmpFile, requireTeacherApproval: true }),
    });
    assert.equal(revRes.status, 409);
    const revJson = await revRes.json();
    assert.equal(revJson.error, 'TEACHER_APPROVAL_REQUIRED');
    assert.equal(revJson.decision, 'NEEDS_REVISION');

    // 5c. APPROVED review -> 200 DEPLOYED + governance transition persisted
    testDb.prepare(`
      UPDATE hitl_chapter_reviews SET decision = 'APPROVED', notes = 'Ready' WHERE chapter_id = ?
    `).run('TMP_GOV_TEST');

    const okRes = await fetch(`${baseUrl}/api/verified-modules/promote`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: hitlTmpFile, requireTeacherApproval: true }),
    });
    assert.equal(okRes.status, 200);
    const okJson = await okRes.json();
    assert.equal(okJson.status, 'promoted');
    assert.equal(okJson.governance_state, 'DEPLOYED');
    assert.equal(okJson.chapterId, 'TMP_GOV_TEST');

    const govRes = await fetch(`${baseUrl}/api/governance/chapters/TMP_GOV_TEST`);
    assert.equal(govRes.status, 200);
    const govJson = await govRes.json();
    assert.equal(govJson.currentState, 'DEPLOYED');
    assert.equal(govJson.transitions.length, 1);
    assert.equal(govJson.transitions[0].from_state, 'APPROVED');
    assert.equal(govJson.transitions[0].to_state, 'DEPLOYED');
  } finally {
    testDb.close();
  }
} finally {
  if (fs.existsSync(hitlTmpPath)) fs.unlinkSync(hitlTmpPath);
  if (fs.existsSync(verifiedTmpPath)) fs.unlinkSync(verifiedTmpPath);
}

console.log('✅ TEAS Evaluator (M = 0.6*H + 0.4*R), 4-Dimension Profile & Server Authority Test PASSED');
} finally {
  await app.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
