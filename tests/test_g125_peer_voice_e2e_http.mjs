import assert from "node:assert/strict";
import {
  attachPeerVoiceE2EHandlers,
  buildPeerVoiceE2ESummary,
  flushOfflinePeerVoiceE2EQueue,
  renderPeerVoiceE2EAuditCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildPeerVoiceE2ESummary({
  centerId: "CTR-03",
  weekId: "2026-W48",
  studentId: "STU-G121-A",
});
assert.equal(summary.ok, true);

const cardHtml = renderPeerVoiceE2EAuditCard(summary);
assert.ok(cardHtml.includes("<form id=\"peer-voice-e2e-form\""));
assert.ok(cardHtml.includes("id=\"peer-voice-e2e-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("peer-voice-e2e-card"));

// 2. Live Fastify HTTP + negative 400 + cross-table SQLite audit + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing centerId
  const badRes = await fetch(`${base}/api/student/peer-voice-e2e-audit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", weekId: "2026-W48", studentId: "STU-G121-A" }),
  });
  assert.equal(badRes.status, 400);

  // Valid cross-table audit save
  const postRes = await fetch(`${base}/api/student/peer-voice-e2e-audit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      weekId: "2026-W48",
      studentId: "STU-G121-A",
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.equal(created.zeroExternalUrls, true);
  assert.ok(created.peer_e2e_sha256.length > 32);

  // Fetch centre peer voice E2E audits
  const getRes = await fetch(`${base}/api/student/CTR-03/peer-voice-e2e-audits`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.audits.length >= 1);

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
      if (id === "peer-voice-e2e-form") {
        return {
          elements: {
            centerId: { value: "CTR-03" },
            weekId: { value: "2026-W48" },
            studentId: { value: "STU-G121-B" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "peer-voice-e2e-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "peer-voice-e2e-status") return statusEl;
      return null;
    },
  };

  attachPeerVoiceE2EHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_peer_voice_e2e_queue") || "[]").length, 1);

  const flushed = await flushOfflinePeerVoiceE2EQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_peer_voice_e2e_queue") || "[]").length, 0);

  console.log("G125_PEER_VOICE_E2E_HTTP_PASS", created.peer_e2e_sha256.slice(0, 12), listed.audits.length);
} finally {
  await app.close();
}
