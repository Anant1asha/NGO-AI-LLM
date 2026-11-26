import assert from "node:assert/strict";
import {
  attachDistrictE2EHandlers,
  buildDistrictE2ECertSummary,
  flushOfflineDistrictE2EQueue,
  renderDistrictE2ECertCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildDistrictE2ECertSummary({
  districtId: "UP-GBN-01",
  targetNodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
});
assert.equal(summary.ok, true);

const cardHtml = renderDistrictE2ECertCard(summary);
assert.ok(cardHtml.includes("<form id=\"district-e2e-cert-form\""));
assert.ok(cardHtml.includes("id=\"district-e2e-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("district-e2e-cert-card"));

// 2. Live Fastify HTTP + negative 400 + cross-table SQLite audit + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing districtId
  const badRes = await fetch(`${base}/api/district/voice-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "", targetNodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD" }),
  });
  assert.equal(badRes.status, 400);

  // Valid cross-table certification save
  const postRes = await fetch(`${base}/api/district/voice-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "UP-GBN-01",
      targetNodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.equal(created.zeroExternalUrls, true);
  assert.ok(created.district_e2e_sha256.length > 32);

  // Fetch district E2E certifications
  const getRes = await fetch(`${base}/api/district/UP-GBN-01/voice-e2e-certifications`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.certifications.length >= 1);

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
      if (id === "district-e2e-cert-form") {
        return {
          elements: {
            districtId: { value: "UP-GBN-01" },
            targetNodeId: { value: "G6_CH07_N4_LIKE_UNLIKE_ADD" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "district-e2e-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "district-e2e-cert-status") return statusEl;
      return null;
    },
  };

  attachDistrictE2EHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_district_e2e_queue") || "[]").length, 1);

  const flushed = await flushOfflineDistrictE2EQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_district_e2e_queue") || "[]").length, 0);

  console.log("G120_DISTRICT_E2E_HTTP_PASS", created.district_e2e_sha256.slice(0, 12), listed.certifications.length);
} finally {
  await app.close();
}
