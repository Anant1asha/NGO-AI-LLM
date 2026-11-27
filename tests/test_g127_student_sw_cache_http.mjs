import assert from "node:assert/strict";
import {
  attachStudentSwCacheHandlers,
  buildStudentSwCacheSummary,
  flushOfflineStudentSwCacheQueue,
  renderStudentSwCacheVerifierCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildStudentSwCacheSummary({
  studentId: "STU-G127-01",
  manifestId: "SWMF-CTR-03-2026-W48",
  expectedAssetCount: 2,
  cachedAssetCount: 2,
});
assert.equal(summary.ok, true);
assert.equal(summary.cacheReady, true);

const cardHtml = renderStudentSwCacheVerifierCard(summary);
assert.ok(cardHtml.includes("<form id=\"student-sw-cache-form\""));
assert.ok(cardHtml.includes("id=\"student-sw-cache-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("student-sw-cache-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing studentId
  const badRes = await fetch(`${base}/api/student/verify-weekly-sw-cache`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "", manifestId: "SWMF-CTR-03-2026-W48", expectedAssetCount: 2, cachedAssetCount: 2 }),
  });
  assert.equal(badRes.status, 400);

  // Valid cache receipt save
  const postRes = await fetch(`${base}/api/student/verify-weekly-sw-cache`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G127-01",
      manifestId: "SWMF-CTR-03-2026-W48",
      expectedAssetCount: 2,
      cachedAssetCount: 2,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.cacheStatus, "CACHE_READY_OFFLINE");
  assert.equal(created.offlineOnly, true);
  assert.ok(created.cache_receipt_sha256.length > 32);

  // Fetch student SW cache receipts
  const getRes = await fetch(`${base}/api/student/STU-G127-01/weekly-sw-cache-receipts`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.receipts.length >= 1);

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
      if (id === "student-sw-cache-form") {
        return {
          elements: {
            studentId: { value: "STU-G127-02" },
            manifestId: { value: "SWMF-CTR-03-2026-W48" },
            expectedAssetCount: { value: "2" },
            cachedAssetCount: { value: "2" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "student-sw-cache-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "student-sw-cache-status") return statusEl;
      return null;
    },
  };

  attachStudentSwCacheHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_student_sw_cache_queue") || "[]").length, 1);

  const flushed = await flushOfflineStudentSwCacheQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_student_sw_cache_queue") || "[]").length, 0);

  console.log("G127_STUDENT_SW_CACHE_HTTP_PASS", created.cache_receipt_sha256.slice(0, 12), listed.receipts.length);
} finally {
  await app.close();
}
