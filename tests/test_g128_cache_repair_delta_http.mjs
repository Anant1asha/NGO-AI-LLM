import assert from "node:assert/strict";
import {
  attachCacheRepairDeltaHandlers,
  buildCacheRepairDeltaSummary,
  flushOfflineCacheRepairDeltaQueue,
  renderCacheRepairDeltaCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildCacheRepairDeltaSummary({
  centerId: "CTR-03",
  studentId: "STU-G128-01",
  manifestId: "SWMF-CTR-03-2026-W48",
  expectedAssetCount: 5,
  cachedAssetCount: 3,
});
assert.equal(summary.ok, true);
assert.equal(summary.missingAssetCount, 2);

const cardHtml = renderCacheRepairDeltaCard(summary);
assert.ok(cardHtml.includes("<form id=\"cache-repair-delta-form\""));
assert.ok(cardHtml.includes("id=\"cache-repair-delta-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("cache-repair-delta-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: cachedAssetCount < 0
  const badRes = await fetch(`${base}/api/teacher/cache-repair-delta`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      studentId: "STU-G128-01",
      manifestId: "SWMF-CTR-03-2026-W48",
      expectedAssetCount: 5,
      cachedAssetCount: -1,
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid delta dispatch save
  const postRes = await fetch(`${base}/api/teacher/cache-repair-delta`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      studentId: "STU-G128-01",
      manifestId: "SWMF-CTR-03-2026-W48",
      expectedAssetCount: 5,
      cachedAssetCount: 3,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.repairMode, "OTA_DELTA_REPAIR_DISPATCHED");
  assert.equal(created.missingAssetCount, 2);
  assert.ok(created.delta_dispatch_sha256.length > 32);

  // Fetch centre cache repair deltas
  const getRes = await fetch(`${base}/api/teacher/CTR-03/cache-repair-deltas`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.dispatches.length >= 1);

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
      if (id === "cache-repair-delta-form") {
        return {
          elements: {
            centerId: { value: "CTR-03" },
            studentId: { value: "STU-G128-02" },
            manifestId: { value: "SWMF-CTR-03-2026-W48" },
            expectedAssetCount: { value: "5" },
            cachedAssetCount: { value: "4" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "cache-repair-delta-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "cache-repair-delta-status") return statusEl;
      return null;
    },
  };

  attachCacheRepairDeltaHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_cache_repair_delta_queue") || "[]").length, 1);

  const flushed = await flushOfflineCacheRepairDeltaQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_cache_repair_delta_queue") || "[]").length, 0);

  console.log("G128_CACHE_REPAIR_DELTA_HTTP_PASS", created.delta_dispatch_sha256.slice(0, 12), listed.dispatches.length);
} finally {
  await app.close();
}
