import assert from "node:assert/strict";
import {
  attachDistrictSolarDispatchHandlers,
  buildDistrictSolarDispatchSummary,
  flushOfflineSolarDispatchQueue,
  renderDistrictSolarDispatchCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildDistrictSolarDispatchSummary({
  districtId: "DIST-GBN-01",
  weekLabel: "2026-W47",
  centerId: "CTR-G103-01",
  batteryPct: 18,
});
assert.equal(summary.ok, true);
assert.equal(summary.priorityTier, "P1_CRITICAL");

const cardHtml = renderDistrictSolarDispatchCard(summary);
assert.ok(cardHtml.includes("<form id=\"district-solar-dispatch-form\""));
assert.ok(cardHtml.includes("id=\"district-dispatch-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("district-solar-dispatch-card"));

// 2. Live Fastify HTTP + negative 400/404 + resolve + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: batteryPct > 100
  const badRes = await fetch(`${base}/api/federation/solar-dispatch`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "DIST-GBN-01",
      weekLabel: "2026-W47",
      centerId: "CTR-G103-01",
      batteryPct: 140,
    }),
  });
  assert.equal(badRes.status, 400);

  // Create dispatch
  const postRes = await fetch(`${base}/api/federation/solar-dispatch`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "DIST-GBN-01",
      weekLabel: "2026-W47",
      centerId: "CTR-G103-01",
      batteryPct: 18,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.priorityTier, "P1_CRITICAL");
  assert.ok(created.dispatch_sha256.length > 32);

  // Negative 404: resolve unknown dispatch
  const missRes = await fetch(`${base}/api/federation/solar-dispatch/DISP-NONE/resolve`, { method: "POST" });
  assert.equal(missRes.status, 404);

  // Resolve created dispatch
  const resRes = await fetch(`${base}/api/federation/solar-dispatch/${created.dispatchId}/resolve`, { method: "POST" });
  assert.equal(resRes.status, 200);
  const resolved = await resRes.json();
  assert.equal(resolved.statusValue, "RESOLVED");

  // List dispatches
  const listRes = await fetch(`${base}/api/federation/solar-dispatches/DIST-GBN-01`);
  assert.equal(listRes.status, 200);
  const listed = await listRes.json();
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
      if (id === "district-solar-dispatch-form") {
        return {
          elements: {
            districtId: { value: "DIST-GBN-01" },
            weekLabel: { value: "2026-W47" },
            centerId: { value: "CTR-G103-02" },
            batteryPct: { value: "25" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "district-dispatch-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "district-solar-dispatch-status") return statusEl;
      return null;
    },
  };

  attachDistrictSolarDispatchHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_solar_dispatch_queue") || "[]").length, 1);

  const flushed = await flushOfflineSolarDispatchQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_solar_dispatch_queue") || "[]").length, 0);

  console.log("G103_SOLAR_DISPATCH_HTTP_PASS", created.dispatch_sha256.slice(0, 12), listed.dispatches.length);
} finally {
  await app.close();
}
