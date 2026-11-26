import assert from "node:assert/strict";
import {
  attachDistrictClosureHandlers,
  buildDistrictClosureSummary,
  flushOfflineDistrictClosureQueue,
  renderDistrictClosureAuditCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildDistrictClosureSummary({
  districtId: "UP-GBN-01",
  dispatchId: "INTV-UP-GBN-01-G6_CH07_N4_LIKE_UNLIKE_ADD",
  preAvgScorePct: 72.5,
  postAvgScorePct: 86.5,
});
assert.equal(summary.ok, true);
assert.equal(summary.closureStatus, "CLOSURE_VERIFIED_RECOVERY");

const cardHtml = renderDistrictClosureAuditCard(summary);
assert.ok(cardHtml.includes("<form id=\"district-closure-audit-form\""));
assert.ok(cardHtml.includes("id=\"district-closure-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("district-closure-audit-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: postAvgScorePct > 100
  const badRes = await fetch(`${base}/api/district/intervention-closure-audit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "UP-GBN-01",
      dispatchId: "INTV-UP-GBN-01-N4",
      preAvgScorePct: 72.5,
      postAvgScorePct: 120,
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid closure audit save
  const postRes = await fetch(`${base}/api/district/intervention-closure-audit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "UP-GBN-01",
      dispatchId: "INTV-UP-GBN-01-N4",
      preAvgScorePct: 72.5,
      postAvgScorePct: 86.5,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.closureStatus, "CLOSURE_VERIFIED_RECOVERY");
  assert.equal(created.deltaPct, 14);
  assert.ok(created.closure_sha256.length > 32);

  // Fetch district closures
  const getRes = await fetch(`${base}/api/district/UP-GBN-01/intervention-closures`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.closures.length >= 1);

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
      if (id === "district-closure-audit-form") {
        return {
          elements: {
            districtId: { value: "UP-GBN-01" },
            dispatchId: { value: "INTV-UP-GBN-01-N4" },
            preAvgScorePct: { value: "74.0" },
            postAvgScorePct: { value: "88.0" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "district-closure-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "district-closure-status") return statusEl;
      return null;
    },
  };

  attachDistrictClosureHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_district_closure_queue") || "[]").length, 1);

  const flushed = await flushOfflineDistrictClosureQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_district_closure_queue") || "[]").length, 0);

  console.log("G119_DISTRICT_CLOSURE_HTTP_PASS", created.closure_sha256.slice(0, 12), listed.closures.length);
} finally {
  await app.close();
}
