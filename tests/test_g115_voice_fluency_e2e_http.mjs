import assert from "node:assert/strict";
import {
  attachVoiceE2EAuditHandlers,
  buildVoiceE2EAuditSummary,
  flushOfflineVoiceE2EQueue,
  renderTeacherCohortDashboard,
  renderVoiceE2EAuditCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildVoiceE2EAuditSummary({
  centerId: "CTR-03",
  studentId: "STU-G115-01",
  quizId: "VQZ-CH07-N4",
});
assert.equal(summary.ok, true);

const cardHtml = renderVoiceE2EAuditCard(summary);
assert.ok(cardHtml.includes("<form id=\"voice-e2e-audit-form\""));
assert.ok(cardHtml.includes("id=\"voice-e2e-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("voice-e2e-audit-card"));

// 2. Live Fastify HTTP + negative 400 + cross-table SQLite audit + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing centerId
  const badRes = await fetch(`${base}/api/voice/ecosystem-e2e-audit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", studentId: "STU-G115-01", quizId: "VQZ-CH07-N4" }),
  });
  assert.equal(badRes.status, 400);

  // Valid cross-table audit save
  const postRes = await fetch(`${base}/api/voice/ecosystem-e2e-audit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      studentId: "STU-G115-01",
      quizId: "VQZ-CH07-N4",
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.equal(created.zeroExternalUrls, true);
  assert.ok(created.voice_e2e_sha256.length > 32);

  // Fetch center voice E2E audits
  const getRes = await fetch(`${base}/api/voice/CTR-03/ecosystem-e2e-audits`);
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
      if (id === "voice-e2e-audit-form") {
        return {
          elements: {
            centerId: { value: "CTR-03" },
            studentId: { value: "STU-G115-02" },
            quizId: { value: "VQZ-CH07-N4" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "voice-e2e-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "voice-e2e-audit-status") return statusEl;
      return null;
    },
  };

  attachVoiceE2EAuditHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_voice_e2e_queue") || "[]").length, 1);

  const flushed = await flushOfflineVoiceE2EQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_voice_e2e_queue") || "[]").length, 0);

  console.log("G115_VOICE_E2E_AUDIT_HTTP_PASS", created.voice_e2e_sha256.slice(0, 12), listed.audits.length);
} finally {
  await app.close();
}
