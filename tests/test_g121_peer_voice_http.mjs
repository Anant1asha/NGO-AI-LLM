import assert from "node:assert/strict";
import {
  attachPeerVoiceHandlers,
  buildPeerVoiceChallengeSummary,
  flushOfflinePeerVoiceQueue,
  renderPeerVoiceChallengeCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildPeerVoiceChallengeSummary({
  challengerId: "STU-G121-A",
  defenderId: "STU-G121-B",
  quizId: "VQZ-CH07-N4",
  challengerScorePct: 92,
  defenderScorePct: 81,
});
assert.equal(summary.ok, true);
assert.equal(summary.winnerId, "STU-G121-A");

const cardHtml = renderPeerVoiceChallengeCard(summary);
assert.ok(cardHtml.includes("<form id=\"peer-voice-challenge-form\""));
assert.ok(cardHtml.includes("id=\"peer-voice-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("peer-voice-challenge-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: challengerId === defenderId
  const badRes = await fetch(`${base}/api/student/peer-voice-challenge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      challengerId: "STU-G121-A",
      defenderId: "STU-G121-A",
      quizId: "VQZ-CH07-N4",
      challengerScorePct: 92,
      defenderScorePct: 81,
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid battle save
  const postRes = await fetch(`${base}/api/student/peer-voice-challenge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      challengerId: "STU-G121-A",
      defenderId: "STU-G121-B",
      quizId: "VQZ-CH07-N4",
      challengerScorePct: 92,
      defenderScorePct: 81,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.winnerId, "STU-G121-A");
  assert.equal(created.eloDelta, 16);
  assert.ok(created.peer_voice_sha256.length > 32);

  // Fetch student peer voice challenges
  const getRes = await fetch(`${base}/api/student/STU-G121-A/peer-voice-challenges`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.battles.length >= 1);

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
      if (id === "peer-voice-challenge-form") {
        return {
          elements: {
            challengerId: { value: "STU-G121-A" },
            defenderId: { value: "STU-G121-C" },
            quizId: { value: "VQZ-CH07-N4" },
            challengerScorePct: { value: "94" },
            defenderScorePct: { value: "85" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "peer-voice-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "peer-voice-challenge-status") return statusEl;
      return null;
    },
  };

  attachPeerVoiceHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_peer_voice_queue") || "[]").length, 1);

  const flushed = await flushOfflinePeerVoiceQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_peer_voice_queue") || "[]").length, 0);

  console.log("G121_PEER_VOICE_HTTP_PASS", created.peer_voice_sha256.slice(0, 12), listed.battles.length);
} finally {
  await app.close();
}
