import assert from "node:assert/strict";
import {
  attachSolarOgDeltaHandlers,
  buildSolarOgDeltaSummary,
  flushOfflineSolarOgDeltaQueue,
  renderSolarOgDeltaCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildSolarOgDeltaSummary({ centerId: "CTR-13" });
assert.equal(summary.ok, true);

const cardHtml = renderSolarOgDeltaCard(summary);
assert.ok(cardHtml.includes("<form id=\"solar-og-delta-form\""));
assert.ok(cardHtml.includes("id=\"solar-og-delta-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("solar-og-delta-card"));

// 2. Live Fastify HTTP + negative 400/404 + G139->G143 delta packet + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty centerId
  const bad400 = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: centre with zero G142 audits
  const bad404 = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-NO-AUDITS-99" }),
  });
  assert.equal(bad404.status, 404);

  // Seed G139 -> G140 -> G141 -> G142 for CTR-13
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      graphId: "OG-FRACTIONS-13",
      centerId: "CTR-13",
      nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD", "N4_WORD"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G143-01",
      graphId: "OG-FRACTIONS-13",
      centerId: "CTR-13",
      masteredNodes: ["N1_PARTS", "N2_EQUIV"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G143-01",
      graphId: "OG-FRACTIONS-13",
      centerId: "CTR-13",
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G143-01",
      graphId: "OG-FRACTIONS-13",
      centerId: "CTR-13",
    }),
  })).status, 200);

  // Execute G143 delta packet bundling
  const r143 = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-13" }),
  });
  assert.equal(r143.status, 200);
  const pkt = await r143.json();
  assert.equal(pkt.offlineOnly, true);
  assert.ok(pkt.auditCount >= 1);
  assert.ok(pkt.compressedBytes > 0);
  assert.ok(pkt.payloadGzipB64.length > 10);
  assert.equal(pkt.delta_packet_sha256.length, 64);

  // Fetch centre delta packets
  const getRes = await fetch(`${base}/api/center/CTR-13/solar-og-delta-packets`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.packets.length >= 1);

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
      if (id === "solar-og-delta-form") {
        return {
          elements: { centerId: { value: "CTR-13" } },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "solar-og-delta-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "solar-og-delta-status") return statusEl;
      return null;
    },
  };

  attachSolarOgDeltaHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_solar_og_delta_queue") || "[]").length, 1);

  const flushed = await flushOfflineSolarOgDeltaQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_solar_og_delta_queue") || "[]").length, 0);

  console.log("G143_SOLAR_DELTA_HTTP_PASS", pkt.delta_packet_sha256.slice(0, 12), listed.packets.length);
} finally {
  await app.close();
}
