import assert from "node:assert/strict";
import {
  attachWeeklySwManifestHandlers,
  buildWeeklySwManifestSummary,
  flushOfflineWeeklySwManifestQueue,
  renderTeacherCohortDashboard,
  renderWeeklySwManifestCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildWeeklySwManifestSummary({
  centerId: "CTR-03",
  weekId: "2026-W48",
  assetCount: 2,
  totalBytes: 2810779,
});
assert.equal(summary.ok, true);

const cardHtml = renderWeeklySwManifestCard(summary);
assert.ok(cardHtml.includes("<form id=\"weekly-sw-manifest-form\""));
assert.ok(cardHtml.includes("id=\"weekly-sw-manifest-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("weekly-sw-manifest-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: assetCount <= 0
  const badRes = await fetch(`${base}/api/teacher/sign-weekly-sw-manifest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-03", weekId: "2026-W48", assetCount: 0, totalBytes: 1000 }),
  });
  assert.equal(badRes.status, 400);

  // Valid manifest sign
  const postRes = await fetch(`${base}/api/teacher/sign-weekly-sw-manifest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      weekId: "2026-W48",
      assetCount: 2,
      totalBytes: 2810779,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.equal(created.zeroExternalUrls, true);
  assert.ok(created.manifest_sha256.length > 32);

  // Fetch centre weekly SW manifests
  const getRes = await fetch(`${base}/api/teacher/CTR-03/weekly-sw-manifests`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.manifests.length >= 1);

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
      if (id === "weekly-sw-manifest-form") {
        return {
          elements: {
            centerId: { value: "CTR-03" },
            weekId: { value: "2026-W49" },
            assetCount: { value: "3" },
            totalBytes: { value: "4100000" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "weekly-sw-manifest-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "weekly-sw-manifest-status") return statusEl;
      return null;
    },
  };

  attachWeeklySwManifestHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_weekly_sw_manifest_queue") || "[]").length, 1);

  const flushed = await flushOfflineWeeklySwManifestQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_weekly_sw_manifest_queue") || "[]").length, 0);

  console.log("G126_WEEKLY_SW_MANIFEST_HTTP_PASS", created.manifest_sha256.slice(0, 12), listed.manifests.length);
} finally {
  await app.close();
}
