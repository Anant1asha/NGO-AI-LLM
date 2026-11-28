import assert from "node:assert/strict";
import {
  attachCacheRepairConfirmHandlers,
  buildCacheRepairConfirmSummary,
  flushOfflineCacheRepairConfirmQueue,
  renderCacheRepairConfirmCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildCacheRepairConfirmSummary({
  studentId: "STU-G129-01",
  dispatchId: "CRDL-CTR-03-STU-G129-01-SWMF-CTR-03-2026-W48",
  expectedAssetCount: 5,
  repairedAssetCount: 5,
});
assert.equal(summary.ok, true);
assert.equal(summary.repairVerified, true);

const cardHtml = renderCacheRepairConfirmCard(summary);
assert.ok(cardHtml.includes("<form id=\"cache-repair-confirm-form\""));
assert.ok(cardHtml.includes("id=\"cache-repair-confirm-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("cache-repair-confirm-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing studentId
  const badRes = await fetch(`${base}/api/student/confirm-cache-repair`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "", dispatchId: "CRDL-1", expectedAssetCount: 5, repairedAssetCount: 5 }),
  });
  assert.equal(badRes.status, 400);

  // Valid repair confirmation save
  const postRes = await fetch(`${base}/api/student/confirm-cache-repair`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G129-01",
      dispatchId: "CRDL-CTR-03-STU-G129-01-SWMF-CTR-03-2026-W48",
      expectedAssetCount: 5,
      repairedAssetCount: 5,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.repairStatus, "CACHE_REPAIRED_VERIFIED");
  assert.equal(created.offlineOnly, true);
  assert.ok(created.repair_confirm_sha256.length > 32);

  // Fetch student repair confirmations
  const getRes = await fetch(`${base}/api/student/STU-G129-01/cache-repair-confirmations`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.confirmations.length >= 1);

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
      if (id === "cache-repair-confirm-form") {
        return {
          elements: {
            studentId: { value: "STU-G129-02" },
            dispatchId: { value: "CRDL-CTR-03-STU-G129-02-SWMF-CTR-03-2026-W48" },
            expectedAssetCount: { value: "5" },
            repairedAssetCount: { value: "5" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "cache-repair-confirm-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "cache-repair-confirm-status") return statusEl;
      return null;
    },
  };

  attachCacheRepairConfirmHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_cache_repair_confirm_queue") || "[]").length, 1);

  const flushed = await flushOfflineCacheRepairConfirmQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_cache_repair_confirm_queue") || "[]").length, 0);

  console.log("G129_CACHE_REPAIR_CONFIRM_HTTP_PASS", created.repair_confirm_sha256.slice(0, 12), listed.confirmations.length);
} finally {
  await app.close();
}
