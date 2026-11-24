import assert from "node:assert/strict";
import {
  attachParentRemediationDigestHandlers,
  buildParentRemediationDigestSummary,
  flushOfflineParentDigestQueue,
  renderParentRemediationDigestCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildParentRemediationDigestSummary({
  studentId: "STU-G107-01",
  centerId: "CTR-03",
  closureId: "CLOSE-CTR-03-CH07",
  chapterId: "NCERT-G06-MATH-CH07",
  clearanceRatePct: 92,
});
assert.equal(summary.ok, true);

const cardHtml = renderParentRemediationDigestCard(summary);
assert.ok(cardHtml.includes("<form id=\"parent-remediation-digest-form\""));
assert.ok(cardHtml.includes("id=\"parent-digest-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("parent-remediation-digest-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: clearanceRatePct > 100
  const badRes = await fetch(`${base}/api/parent/remediation-digest-qr`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G107-01",
      centerId: "CTR-03",
      closureId: "CLOSE-CTR-03-CH07",
      chapterId: "NCERT-G06-MATH-CH07",
      clearanceRatePct: 120,
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid digest generation
  const postRes = await fetch(`${base}/api/parent/remediation-digest-qr`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G107-01",
      centerId: "CTR-03",
      closureId: "CLOSE-CTR-03-CH07",
      chapterId: "NCERT-G06-MATH-CH07",
      clearanceRatePct: 92,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.ok(created.digest_sha256.length > 32);

  // Fetch parent digests
  const getRes = await fetch(`${base}/api/parent/STU-G107-01/remediation-digests`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.digests.length >= 1);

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
      if (id === "parent-remediation-digest-form") {
        return {
          elements: {
            studentId: { value: "STU-G107-02" },
            centerId: { value: "CTR-03" },
            closureId: { value: "CLOSE-CTR-03-CH07" },
            chapterId: { value: "NCERT-G06-MATH-CH07" },
            clearanceRatePct: { value: "88" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "parent-digest-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "parent-remediation-digest-status") return statusEl;
      return null;
    },
  };

  attachParentRemediationDigestHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_parent_digest_queue") || "[]").length, 1);

  const flushed = await flushOfflineParentDigestQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_parent_digest_queue") || "[]").length, 0);

  console.log("G107_PARENT_DIGEST_QR_HTTP_PASS", created.digest_sha256.slice(0, 12), listed.digests.length);
} finally {
  await app.close();
}
