import assert from "node:assert/strict";
import {
  attachParentQrVerifierHandlers,
  flushOfflineParentQrVerifierQueue,
  parseParentVoiceQrPayload,
  renderParentQrVerifierCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

const SAMPLE_VQR = "AASHA-VQR|VQR-CTR-03-2026-W48-STU-G121-A|STU-G121-A|CTR-03|1232|57fcab3f8295";

// 1. Verify interactive PWA card markup & parser
const parsed = parseParentVoiceQrPayload(SAMPLE_VQR);
assert.equal(parsed.ok, true);
assert.equal(parsed.studentId, "STU-G121-A");
assert.equal(parsed.eloScore, 1232);

const cardHtml = renderParentQrVerifierCard({ qrPayload: SAMPLE_VQR });
assert.ok(cardHtml.includes("<form id=\"parent-qr-verifier-form\""));
assert.ok(cardHtml.includes("id=\"parent-qr-verifier-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("parent-qr-verifier-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: malformed QR payload
  const badRes = await fetch(`${base}/api/parent/verify-voice-qr`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ qrPayload: "TAMPERED_QR" }),
  });
  assert.equal(badRes.status, 400);

  // Valid QR verification receipt
  const postRes = await fetch(`${base}/api/parent/verify-voice-qr`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ qrPayload: SAMPLE_VQR }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.familyVerified, true);
  assert.equal(created.offlineOnly, true);
  assert.ok(created.receipt_sha256.length > 32);

  // Fetch student QR verification receipts
  const getRes = await fetch(`${base}/api/parent/STU-G121-A/voice-qr-verifications`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.verifications.length >= 1);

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
      if (id === "parent-qr-verifier-form") {
        return {
          elements: { qrPayload: { value: SAMPLE_VQR } },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "parent-qr-verifier-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "parent-qr-verifier-status") return statusEl;
      return null;
    },
  };

  attachParentQrVerifierHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_parent_qr_verifier_queue") || "[]").length, 1);

  const flushed = await flushOfflineParentQrVerifierQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_parent_qr_verifier_queue") || "[]").length, 0);

  console.log("G124_PARENT_QR_VERIFIER_HTTP_PASS", created.receipt_sha256.slice(0, 12), listed.verifications.length);
} finally {
  await app.close();
}
