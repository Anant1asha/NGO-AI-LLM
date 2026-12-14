import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  TEAS_EVALUATION_VERSION,
  validateQuestionContract,
  evaluateAttemptWithAnswerKey,
  computeTeasMastery,
} from '../Aasha-AI/server/teas_evaluator.mjs';
import { syncNowWithServer } from '../Aasha-AI/aasha-student-pwa/src/sync.js';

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

  // Replay / additional event on same chapter must NOT mint duplicate chapter coins
  const replayRes = await fetch(`${baseUrl}/api/sync/quiz-results`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      studentId: 'stu_teas_01',
      events: [{ id: 'ev_good_3', chapterId: 'CH_FRAC', nodeId: 'N3', score: 90 }],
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

  console.log('✅ TEAS Evaluator (M = 0.6*H + 0.4*R) & Server Authority Test PASSED');
} finally {
  await app.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
