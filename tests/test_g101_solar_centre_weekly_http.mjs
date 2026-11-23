import assert from "node:assert/strict";
import {
  attachSolarCentreRollupHandlers,
  buildSolarCentreWeeklyRollupSummary,
  flushOfflineSolarRollupQueue,
  renderSolarCentreWeeklyRollupCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildSolarCentreWeeklyRollupSummary({
  centerId: "CTR-G101-01",
  weekLabel: "2026-W47",
  batteryPct: 84,
  solarYieldWh: 2200,
  activeLearners: 36,
});
assert.equal(summary.ok, true);
assert.equal(summary.powerHealthTier, "OPTIMAL_SOLAR");

const cardHtml = renderSolarCentreWeeklyRollupCard(summary);
assert.ok(cardHtml.includes("<form id=\"solar-centre-rollup-form\""));
assert.ok(cardHtml.includes("id=\"solar-rollup-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("solar-centre-weekly-rollup-card"));

// 2. Live Fastify HTTP + negative 400 + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: batteryPct > 100
  const badRes = await fetch(`${base}/api/centre/solar-weekly-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G101-01",
      weekLabel: "2026-W47",
      batteryPct: 120,
      solarYieldWh: 1000,
      activeLearners: 20,
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid rollup save
  const postRes = await fetch(`${base}/api/centre/solar-weekly-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G101-01",
      weekLabel: "2026-W47",
      batteryPct: 84,
      solarYieldWh: 2200,
      activeLearners: 36,
      modulesCompleted: 112,
      avgMasteryPct: 88,
    }),
  });
  assert.equal(postRes.status, 200);
  const saved = await postRes.json();
  assert.equal(saved.powerHealthTier, "OPTIMAL_SOLAR");
  assert.ok(saved.rollup_sha256.length > 32);

  // List rollups
  const getRes = await fetch(`${base}/api/centre/CTR-G101-01/solar-weekly-rollups`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.rollups.length >= 1);
  assert.equal(listed.latestHealthTier, "OPTIMAL_SOLAR");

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
      if (id === "solar-centre-rollup-form") {
        return {
          elements: {
            centerId: { value: "CTR-G101-01" },
            weekLabel: { value: "2026-W48" },
            batteryPct: { value: "78" },
            solarYieldWh: { value: "1950" },
            activeLearners: { value: "38" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "solar-rollup-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "solar-centre-rollup-status") {
        return statusEl;
      }
      return null;
    },
  };

  attachSolarCentreRollupHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_solar_rollup_queue") || "[]").length, 1);

  const flushed = await flushOfflineSolarRollupQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_solar_rollup_queue") || "[]").length, 0);

  console.log("G101_SOLAR_ROLLUP_HTTP_PASS", saved.rollup_sha256.slice(0, 12), listed.rollups.length);
} finally {
  await app.close();
}
