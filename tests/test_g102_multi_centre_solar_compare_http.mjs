import assert from "node:assert/strict";
import {
  attachMultiCentreSolarCompareHandlers,
  buildMultiCentreSolarCompareSummary,
  renderMultiCentreSolarCompareCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildMultiCentreSolarCompareSummary({
  weekLabel: "2026-W47",
  centerIds: ["CTR-G102-A", "CTR-G102-B"],
});
assert.equal(summary.ok, true);

const cardHtml = renderMultiCentreSolarCompareCard(summary);
assert.ok(cardHtml.includes("<form id=\"multi-centre-solar-compare-form\""));
assert.ok(cardHtml.includes("id=\"multi-centre-solar-compare-status\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("multi-centre-solar-compare-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite multi-centre compare + DOM submit
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Seed two centres via G101 endpoint
  await fetch(`${base}/api/centre/solar-weekly-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G102-A",
      weekLabel: "2026-W47",
      batteryPct: 92,
      solarYieldWh: 2600,
      activeLearners: 44,
      avgMasteryPct: 90,
    }),
  });
  await fetch(`${base}/api/centre/solar-weekly-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G102-B",
      weekLabel: "2026-W47",
      batteryPct: 24,
      solarYieldWh: 550,
      activeLearners: 22,
      avgMasteryPct: 76,
    }),
  });

  // Negative 400: fewer than 2 centres
  const badRes = await fetch(`${base}/api/federation/solar-compare-verify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ weekLabel: "2026-W47", centerIds: ["CTR-G102-A"] }),
  });
  assert.equal(badRes.status, 400);

  // Valid POST compare
  const cmpRes = await fetch(`${base}/api/federation/solar-compare-verify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ weekLabel: "2026-W47", centerIds: ["CTR-G102-A", "CTR-G102-B"] }),
  });
  assert.equal(cmpRes.status, 200);
  const cmpData = await cmpRes.json();
  assert.equal(cmpData.topCentreId, "CTR-G102-A");
  assert.ok(cmpData.atRiskCentres.includes("CTR-G102-B"));
  assert.ok(cmpData.compare_sha256.length > 32);

  // GET weekly federation compare
  const getRes = await fetch(`${base}/api/federation/solar-compare/2026-W47`);
  assert.equal(getRes.status, 200);
  const getData = await getRes.json();
  assert.ok(getData.centresCompared >= 2);

  // Interactive DOM submit handler
  const listeners = {};
  const statusEl = { textContent: "" };
  const docStub = {
    getElementById: (id) => {
      if (id === "multi-centre-solar-compare-form") {
        return {
          elements: {
            weekLabel: { value: "2026-W47" },
            centerIdsCsv: { value: "CTR-G102-A,CTR-G102-B" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "multi-centre-solar-compare-status") return statusEl;
      return null;
    },
  };
  attachMultiCentreSolarCompareHandlers(docStub, fetch, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.ok(statusEl.textContent.includes("Top Centre: CTR-G102-A"));

  console.log("G102_FEDERATION_COMPARE_HTTP_PASS", cmpData.compare_sha256.slice(0, 12), getData.centresCompared);
} finally {
  await app.close();
}
