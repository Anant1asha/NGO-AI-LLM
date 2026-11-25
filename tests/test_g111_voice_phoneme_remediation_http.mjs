import assert from "node:assert/strict";
import {
  attachVoicePhonemeRemediationHandlers,
  buildVoicePhonemeRemediationQuizSummary,
  flushOfflineVoiceQuizQueue,
  renderTeacherCohortDashboard,
  renderVoicePhonemeRemediationQuizCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildVoicePhonemeRemediationQuizSummary({
  chapterId: "NCERT-G06-MATH-CH07",
  nodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
  promptHi: "समान हर वाले भिन्नों को जोड़ें",
});
assert.equal(summary.ok, true);

const cardHtml = renderVoicePhonemeRemediationQuizCard(summary);
assert.ok(cardHtml.includes("<form id=\"voice-phoneme-remediation-form\""));
assert.ok(cardHtml.includes("id=\"voice-quiz-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("voice-phoneme-remediation-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing promptHi
  const badRes = await fetch(`${base}/api/student/voice-phoneme-remediation-quiz`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ chapterId: "NCERT-G06-MATH-CH07", nodeId: "G6_CH07_N4", promptHi: "" }),
  });
  assert.equal(badRes.status, 400);

  // Valid quiz save
  const postRes = await fetch(`${base}/api/student/voice-phoneme-remediation-quiz`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      chapterId: "NCERT-G06-MATH-CH07",
      nodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
      promptHi: "समान हर वाले भिन्नों को जोड़ें",
      language: "hi",
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.ok(created.cueCount >= 4);
  assert.ok(created.quiz_sha256.length > 32);

  // Fetch chapter quizzes
  const getRes = await fetch(`${base}/api/student/voice-phoneme-remediation-quizzes/NCERT-G06-MATH-CH07`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.quizzes.length >= 1);

  // Interactive DOM offline queue fallback & flush
  const memStore = new Map();
  const storage = {
    getItem: (k) => memStore.get(k) ?? null,
    setItem: (k, v) => memStore.set(k, String(v)),
  };
  const listeners = {};
  const statusEl = { textContent: "" };
  const docStub = {
    getElementById: (id) => {
      if (id === "voice-phoneme-remediation-form") {
        return {
          elements: {
            chapterId: { value: "NCERT-G06-MATH-CH07" },
            nodeId: { value: "G6_CH07_N5_EQUIV_FRAC" },
            promptHi: { value: "तुल्य भिन्न की पहचान करें" },
            language: { value: "hi" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "voice-quiz-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "voice-phoneme-remediation-status") return statusEl;
      return null;
    },
  };

  attachVoicePhonemeRemediationHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_voice_quiz_queue") || "[]").length, 1);

  const flushed = await flushOfflineVoiceQuizQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_voice_quiz_queue") || "[]").length, 0);

  console.log("G111_VOICE_REMEDIATION_HTTP_PASS", created.quiz_sha256.slice(0, 12), listed.quizzes.length);
} finally {
  await app.close();
}
