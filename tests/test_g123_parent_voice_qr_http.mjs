import assert from "node:assert/strict";
import {
  attachParentVoiceQrHandlers,
  buildParentVoiceQrSummary,
  flushOfflineParentVoiceQrQueue,
  renderParentVoiceQrBadgeCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildParentVoiceQrSummary({
  studentId: "STU-G121-A",
  centerId: "CTR-03",
  weekId: "2026-W48",
  eloScore: 1232,
  rank: 1,
});
assert.equal(summary.ok, true);

const cardHtml = renderParentVoiceQrBadgeCard(summary);
assert.ok(cardHtml.includes("<form id=\"parent-voice-qr-form\""));
assert.ok(cardHtml.includes("id=\"parent-voice-qr-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("parent-voice-qr-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: invalid eloScore
  const badRes = await fetch(`${base}/api/parent/voice-qr-badge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G121-A", centerId: "CTR-03", weekId: "2026-W48", eloScore: 9999, rank: 1 }),
  });
  assert.equal(badRes.status, 400);

  // Valid QR badge issue
  const postRes = await fetch(`${base}/api/parent/voice-qr-badge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G121-A",
      centerId: "CTR-03",
      weekId: "2026-W48",
      eloScore: 1232,
      rank: 1,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.ok(created.qrPayload.startsWith("AASHA-VQR|"));
  assert.equal(created.offlineOnly, true);
  assert.ok(created.badge_sha256.length > 32);

  // Fetch student QR badges
  const getRes = await fetch(`${base}/api/parent/STU-G121-A/voice-qr-badges`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.badges.length >= 1);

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
      if (id === "parent-voice-qr-form") {
        return {
          elements: {
            studentId: { value: "STU-G121-B" },
            centerId: { value: "CTR-03" },
            weekId: { value: "2026-W48" },
            eloScore: { value: "1210" },
            rank: { value: "2" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "parent-voice-qr-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "parent-voice-qr-status") return statusEl;
      return null;
    },
  };

  attachParentVoiceQrHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_parent_voice_qr_queue") || "[]").length, 1);

  const flushed = await flushOfflineParentVoiceQrQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_parent_voice_qr_queue") || "[]").length, 0);

  console.log("G123_PARENT_VOICE_QR_HTTP_PASS", created.badge_sha256.slice(0, 12), listed.badges.length);
} finally {
  await app.close();
}
