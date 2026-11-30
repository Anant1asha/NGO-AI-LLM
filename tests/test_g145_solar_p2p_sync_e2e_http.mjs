import assert from "node:assert/strict";
import {
  attachSolarP2PSyncE2EHandlers,
  buildSolarP2PSyncE2ESummary,
  flushOfflineSolarP2PSyncE2EQueue,
  renderSolarP2PSyncE2ECard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildSolarP2PSyncE2ESummary({
  centerId: "CTR-15",
  receiverNodeId: "DIST-NODE-15",
});
assert.equal(summary.ok, true);

const cardHtml = renderSolarP2PSyncE2ECard(summary);
assert.ok(cardHtml.includes("<form id=\"solar-p2p-sync-e2e-form\""));
assert.ok(cardHtml.includes("id=\"solar-p2p-sync-e2e-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("solar-p2p-sync-e2e-card"));

// 2. Live Fastify HTTP + negative 400/404 + G139->G143->G144->G145 flow + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty fields
  const bad400 = await fetch(`${base}/api/district/solar-p2p-sync-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", receiverNodeId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G143/G144 records
  const bad404 = await fetch(`${base}/api/district/solar-p2p-sync-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-MISSING-99", receiverNodeId: "DIST-MISSING-99" }),
  });
  assert.equal(bad404.status, 404);

  // Seed G139 -> G140 -> G141 -> G142 -> G143 -> G144 for CTR-15 / DIST-NODE-15
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      graphId: "OG-FRACTIONS-15",
      centerId: "CTR-15",
      nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD", "N4_WORD"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G145-01",
      graphId: "OG-FRACTIONS-15",
      centerId: "CTR-15",
      masteredNodes: ["N1_PARTS", "N2_EQUIV"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G145-01", graphId: "OG-FRACTIONS-15", centerId: "CTR-15" }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G145-01", graphId: "OG-FRACTIONS-15", centerId: "CTR-15" }),
  })).status, 200);

  const pktRes = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-15" }),
  });
  assert.equal(pktRes.status, 200);
  const pkt = await pktRes.json();

  assert.equal((await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      receiverNodeId: "DIST-NODE-15",
      centerId: "CTR-15",
      payloadGzipB64: pkt.payloadGzipB64,
      expectedDeltaSha256: pkt.delta_packet_sha256,
    }),
  })).status, 200);

  // Execute G145 sync E2E certification
  const r145 = await fetch(`${base}/api/district/solar-p2p-sync-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-15", receiverNodeId: "DIST-NODE-15" }),
  });
  assert.equal(r145.status, 200);
  const cert = await r145.json();
  assert.equal(cert.offlineOnly, true);
  assert.equal(cert.chainedStages.length, 3);
  assert.equal(cert.sync_e2e_cert_sha256.length, 64);

  // Fetch receiver sync E2E certs
  const getRes = await fetch(`${base}/api/district/DIST-NODE-15/solar-p2p-sync-e2e-certs`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.certs.length >= 1);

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
      if (id === "solar-p2p-sync-e2e-form") {
        return {
          elements: {
            centerId: { value: "CTR-15" },
            receiverNodeId: { value: "DIST-NODE-15" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "solar-p2p-sync-e2e-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "solar-p2p-sync-e2e-status") return statusEl;
      return null;
    },
  };

  attachSolarP2PSyncE2EHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_solar_p2p_e2e_queue") || "[]").length, 1);

  const flushed = await flushOfflineSolarP2PSyncE2EQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_solar_p2p_e2e_queue") || "[]").length, 0);

  console.log("G145_SOLAR_SYNC_E2E_HTTP_PASS", cert.sync_e2e_cert_sha256.slice(0, 12), listed.certs.length);
} finally {
  await app.close();
}
