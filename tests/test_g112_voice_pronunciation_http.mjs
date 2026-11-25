import assert from "node:assert/strict";
import {
  attachVoicePronunciationAttemptHandlers,
  buildVoicePronunciationAttemptSummary,
  flushOfflineVoiceAttemptQueue,
  renderTeacherCohortDashboard,
  renderVoicePronunciationAttemptCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildVoicePronunciationAttemptSummary({
  studentId: "STU-G112-01",
  quizId: "VQZ-CH07-N4",
  expectedText: "समान हर वाले भिन्नों",
  spokenText: "समान हर वाले भिन्नों",
});
assert.equal(summary.ok, true);
assert.equal(summary.pronunciationScorePct, 100);

const cardHtml = renderVoicePronunciationAttemptCard(summary);
assert.ok(cardHtml.includes("<form id=\"voice-pronunciation-attempt-form\""));
assert.ok(cardHtml.includes("id=\"voice-attempt-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("voice-pronunciation-attempt-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty expectedTokens
  const badRes = await fetch(`${base}/api/student/voice-phoneme-attempt`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G112-01", quizId: "VQZ-CH07-N4", expectedTokens: [], spokenTokens: ["a"] }),
  });
  assert.equal(badRes.status, 400);

  // Valid attempt score
  const postRes = await fetch(`${base}/api/student/voice-phoneme-attempt`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G112-01",
      quizId: "VQZ-CH07-N4",
      expectedTokens: ["समान", "हर", "वाले", "भिन्नों"],
      spokenTokens: ["समान", "हर", "वाले", "भिन्नों"],
    }),
  });
  assert.equal(postRes.status, 200);
  const scored = await postRes.json();
  assert.equal(scored.masteryCleared, true);
  assert.ok(scored.attempt_sha256.length > 32);

  // Fetch student attempts
  const getRes = await fetch(`${base}/api/student/STU-G112-01/voice-phoneme-attempts`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.attempts.length >= 1);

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
      if (id === "voice-pronunciation-attempt-form") {
        return {
          elements: {
            studentId: { value: "STU-G112-02" },
            quizId: { value: "VQZ-CH07-N5" },
            expectedText: { value: "तुल्य भिन्न" },
            spokenText: { value: "तुल्य भिन्न" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "voice-attempt-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "voice-pronunciation-attempt-status") return statusEl;
      return null;
    },
  };

  attachVoicePronunciationAttemptHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_voice_attempt_queue") || "[]").length, 1);

  const flushed = await flushOfflineVoiceAttemptQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_voice_attempt_queue") || "[]").length, 0);

  console.log("G112_VOICE_ATTEMPT_HTTP_PASS", scored.attempt_sha256.slice(0, 12), listed.avgScorePct);
} finally {
  await app.close();
}
