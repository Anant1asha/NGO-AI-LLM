import assert from "node:assert/strict";
import {
  attachParentSevaQrHandlers,
  buildParentSevaCertificateQrSummary,
  flushOfflineParentSevaQueue,
  renderParentSevaCertificateQrCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildParentSevaCertificateQrSummary({
  studentId: "STU-G99-01",
  badgeId: "BADGE-TOURN-G99-01",
  chapterId: "SCI_CH08",
  badgeTier: "GOLD_SEVA_CHAMPION",
  xpAwarded: 60,
});
assert.equal(summary.ok, true);

const cardHtml = renderParentSevaCertificateQrCard(summary);
assert.ok(cardHtml.includes("<form id=\"parent-seva-qr-verify-form\""));
assert.ok(cardHtml.includes("id=\"parent-seva-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("parent-seva-certificate-qr-card"));

// 2. Live Fastify HTTP + negative 400 tamper/bounds + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: tampered expectedSha256
  const tamperRes = await fetch(`${base}/api/parent/verify-seva-certificate-qr`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G99-01",
      badgeId: "BADGE-G99-01",
      chapterId: "SCI_CH08",
      badgeTier: "GOLD_SEVA_CHAMPION",
      xpAwarded: 60,
      expectedSha256: "0000tampered0000",
    }),
  });
  assert.equal(tamperRes.status, 400);

  // Valid verification
  const verRes = await fetch(`${base}/api/parent/verify-seva-certificate-qr`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G99-01",
      badgeId: "BADGE-G99-01",
      chapterId: "SCI_CH08",
      badgeTier: "GOLD_SEVA_CHAMPION",
      xpAwarded: 60,
    }),
  });
  assert.equal(verRes.status, 200);
  const verified = await verRes.json();
  assert.equal(verified.verified, true);
  assert.ok(verified.certificate_sha256.length > 32);

  // Fetch parent certificates
  const listRes = await fetch(`${base}/api/parent/STU-G99-01/seva-certificates`);
  assert.equal(listRes.status, 200);
  const listed = await listRes.json();
  assert.ok(listed.verifiedCount >= 1);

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
      if (id === "parent-seva-qr-verify-form") {
        return {
          elements: {
            studentId: { value: "STU-G99-02" },
            badgeId: { value: "BADGE-G99-02" },
            chapterId: { value: "SCI_CH08" },
            badgeTier: { value: "SILVER_ARENA_FINALIST" },
            xpAwarded: { value: "40" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "parent-seva-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "parent-seva-qr-status") {
        return statusEl;
      }
      return null;
    },
  };

  attachParentSevaQrHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_parent_seva_queue") || "[]").length, 1);

  const flushed = await flushOfflineParentSevaQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_parent_seva_queue") || "[]").length, 0);

  console.log("G99_PARENT_SEVA_QR_HTTP_PASS", verified.certificate_sha256.slice(0, 12), listed.verifiedCount);
} finally {
  await app.close();
}
