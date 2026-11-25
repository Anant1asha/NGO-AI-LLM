import assert from "node:assert/strict";
import {
  attachParentVoiceProgressHandlers,
  buildParentVoiceProgressSummary,
  flushOfflineParentVoiceQueue,
  renderParentVoiceProgressAudioCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildParentVoiceProgressSummary({
  studentId: "STU-G114-01",
  centerId: "CTR-03",
  quizId: "VQZ-CH07-N4",
  avgScorePct: 91,
});
assert.equal(summary.ok, true);

const cardHtml = renderParentVoiceProgressAudioCard(summary);
assert.ok(cardHtml.includes("<form id=\"parent-voice-progress-form\""));
assert.ok(cardHtml.includes("id=\"parent-voice-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("parent-voice-progress-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: avgScorePct > 100
  const badRes = await fetch(`${base}/api/parent/voice-fluency-progress-card`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G114-01", centerId: "CTR-03", quizId: "VQZ-CH07-N4", avgScorePct: 120 }),
  });
  assert.equal(badRes.status, 400);

  // Valid card save
  const postRes = await fetch(`${base}/api/parent/voice-fluency-progress-card`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G114-01",
      centerId: "CTR-03",
      quizId: "VQZ-CH07-N4",
      avgScorePct: 91,
      fluencyTier: "FLUENCY_MASTERED",
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.ok(created.voice_card_sha256.length > 32);

  // Fetch parent voice cards
  const getRes = await fetch(`${base}/api/parent/STU-G114-01/voice-fluency-cards`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.cards.length >= 1);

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
      if (id === "parent-voice-progress-form") {
        return {
          elements: {
            studentId: { value: "STU-G114-02" },
            centerId: { value: "CTR-03" },
            quizId: { value: "VQZ-CH07-N5" },
            avgScorePct: { value: "88" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "parent-voice-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "parent-voice-progress-status") return statusEl;
      return null;
    },
  };

  attachParentVoiceProgressHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_parent_voice_queue") || "[]").length, 1);

  const flushed = await flushOfflineParentVoiceQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_parent_voice_queue") || "[]").length, 0);

  console.log("G114_PARENT_VOICE_CARD_HTTP_PASS", created.voice_card_sha256.slice(0, 12), listed.cards.length);
} finally {
  await app.close();
}
