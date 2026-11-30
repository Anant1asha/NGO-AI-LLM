import assert from "node:assert/strict";
import {
  attachSolarOgReceiveHandlers,
  buildSolarOgDeltaReceiptSummary,
  flushOfflineSolarOgReceiveQueue,
  renderSolarOgDeltaReceiptCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildSolarOgDeltaReceiptSummary({
  receiverNodeId: "DIST-NODE-14",
  centerId: "CTR-14",
});
assert.equal(summary.ok, true);

const cardHtml = renderSolarOgDeltaReceiptCard(summary);
assert.ok(cardHtml.includes("<form id=\"solar-og-receive-form\""));
assert.ok(cardHtml.includes("id=\"solar-og-receive-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("solar-og-receive-card"));

// 2. Live Fastify HTTP + negative 400/409 + G139->G143->G144 receive + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing fields
  const bad400 = await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ receiverNodeId: "", centerId: "", payloadGzipB64: "" }),
  });
  assert.equal(bad400.status, 400);

  // Seed G139 -> G140 -> G141 -> G142 -> G143 for CTR-14
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      graphId: "OG-FRACTIONS-14",
      centerId: "CTR-14",
      nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD", "N4_WORD"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G144-01",
      graphId: "OG-FRACTIONS-14",
      centerId: "CTR-14",
      masteredNodes: ["N1_PARTS", "N2_EQUIV"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G144-01", graphId: "OG-FRACTIONS-14", centerId: "CTR-14" }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G144-01", graphId: "OG-FRACTIONS-14", centerId: "CTR-14" }),
  })).status, 200);

  const pktRes = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-14" }),
  });
  assert.equal(pktRes.status, 200);
  const pkt = await pktRes.json();

  // Negative 409: tampered expectedDeltaSha256
  const bad409 = await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      receiverNodeId: "DIST-NODE-14",
      centerId: "CTR-14",
      payloadGzipB64: pkt.payloadGzipB64,
      expectedDeltaSha256: "f".repeat(64),
    }),
  });
  assert.equal(bad409.status, 409);

  // Execute G144 valid receive & import
  const r144 = await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      receiverNodeId: "DIST-NODE-14",
      centerId: "CTR-14",
      payloadGzipB64: pkt.payloadGzipB64,
      expectedDeltaSha256: pkt.delta_packet_sha256,
    }),
  });
  assert.equal(r144.status, 200);
  const rcpt = await r144.json();
  assert.equal(rcpt.offlineOnly, true);
  assert.ok(rcpt.importedAuditCount >= 1);
  assert.equal(rcpt.receipt_sha256.length, 64);

  // Fetch receiver receipts
  const getRes = await fetch(`${base}/api/district/DIST-NODE-14/solar-og-delta-receipts`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.receipts.length >= 1);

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
      if (id === "solar-og-receive-form") {
        return {
          elements: {
            receiverNodeId: { value: "DIST-NODE-14" },
            centerId: { value: "CTR-14" },
            payloadGzipB64: { value: pkt.payloadGzipB64 },
            expectedDeltaSha256: { value: pkt.delta_packet_sha256 },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "solar-og-receive-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "solar-og-receive-status") return statusEl;
      return null;
    },
  };

  attachSolarOgReceiveHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_solar_og_receive_queue") || "[]").length, 1);

  const flushed = await flushOfflineSolarOgReceiveQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_solar_og_receive_queue") || "[]").length, 0);

  console.log("G144_SOLAR_RECEIVE_HTTP_PASS", rcpt.receipt_sha256.slice(0, 12), listed.receipts.length);
} finally {
  await app.close();
}
