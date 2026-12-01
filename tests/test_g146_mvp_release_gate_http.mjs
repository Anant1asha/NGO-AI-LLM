import assert from "node:assert/strict";
import {
  attachMvpReleaseGateHandlers,
  buildMvpReleaseGateSummary,
  flushOfflineMvpReleaseGateQueue,
  renderMvpReleaseGateCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildMvpReleaseGateSummary({
  releaseTag: "MVP-2026-12-31-RC1",
  districtId: "DIST-GBN-16",
  centerId: "CTR-16",
  maxHtmlBytes: 6737167,
});
assert.equal(summary.ok, true);

const cardHtml = renderMvpReleaseGateCard(summary);
assert.ok(cardHtml.includes("<form id=\"mvp-release-gate-form\""));
assert.ok(cardHtml.includes("id=\"mvp-release-gate-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("mvp-release-gate-card"));

// 2. Live Fastify HTTP + negative 400/404 + full 3-pipeline seed -> G146 gate + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: oversized HTML bundle > 20 MiB
  const bad400 = await fetch(`${base}/api/release/dec2026-mvp-gate`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      releaseTag: "MVP-2026-12-31-RC1",
      districtId: "DIST-GBN-16",
      centerId: "CTR-16",
      maxHtmlBytes: 25000000,
    }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G138/G142/G145 certs
  const bad404 = await fetch(`${base}/api/release/dec2026-mvp-gate`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      releaseTag: "MVP-2026-12-31-RC1",
      districtId: "DIST-MISSING-99",
      centerId: "CTR-MISSING-99",
      maxHtmlBytes: 6737167,
    }),
  });
  assert.equal(bad404.status, 404);

  // Seed Pipeline 1 (G131-G138)
  assert.equal((await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-16", studentId: "STU-G146-01", sessionDate: "2026-12-01", attendanceStatus: "PRESENT" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-16", studentId: "STU-G146-01", streakDays: 7 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G146-01", centerId: "CTR-16", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G146-01", centerId: "CTR-16", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-16" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-16" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-16", centerIds: ["CTR-16"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/attendance-to-board-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-16", centerId: "CTR-16", studentId: "STU-G146-01" }),
  })).status, 200);

  // Seed Pipeline 2 (G139-G142)
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ graphId: "OG-FRACTIONS-16", centerId: "CTR-16", nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G146-01", graphId: "OG-FRACTIONS-16", centerId: "CTR-16", masteredNodes: ["N1_PARTS"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G146-01", graphId: "OG-FRACTIONS-16", centerId: "CTR-16" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G146-01", graphId: "OG-FRACTIONS-16", centerId: "CTR-16" }),
  })).status, 200);

  // Seed Pipeline 3 (G143-G145)
  const pktRes = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-16" }),
  });
  assert.equal(pktRes.status, 200);
  const pkt = await pktRes.json();
  assert.equal((await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      receiverNodeId: "DIST-GBN-16",
      centerId: "CTR-16",
      payloadGzipB64: pkt.payloadGzipB64,
      expectedDeltaSha256: pkt.delta_packet_sha256,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/solar-p2p-sync-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-16", receiverNodeId: "DIST-GBN-16" }),
  })).status, 200);

  // Execute G146 Dec 2026 MVP Release Gate
  const r146 = await fetch(`${base}/api/release/dec2026-mvp-gate`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      releaseTag: "MVP-2026-12-31-RC1",
      districtId: "DIST-GBN-16",
      centerId: "CTR-16",
      maxHtmlBytes: 6737167,
    }),
  });
  assert.equal(r146.status, 200);
  const gate = await r146.json();
  assert.equal(gate.offlineOnly, true);
  assert.equal(gate.gateStatus, "MVP_RELEASE_READY");
  assert.equal(gate.readinessScore, 100);
  assert.equal(gate.release_gate_sha256.length, 64);

  // Fetch district release gates
  const getRes = await fetch(`${base}/api/release/DIST-GBN-16/dec2026-mvp-gates`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.gates.length >= 1);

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
      if (id === "mvp-release-gate-form") {
        return {
          elements: {
            releaseTag: { value: "MVP-2026-12-31-RC1" },
            districtId: { value: "DIST-GBN-16" },
            centerId: { value: "CTR-16" },
            maxHtmlBytes: { value: "6737167" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "mvp-release-gate-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "mvp-release-gate-status") return statusEl;
      return null;
    },
  };

  attachMvpReleaseGateHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_mvp_release_gate_queue") || "[]").length, 1);

  const flushed = await flushOfflineMvpReleaseGateQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_mvp_release_gate_queue") || "[]").length, 0);

  console.log("G146_MVP_GATE_HTTP_PASS", gate.release_gate_sha256.slice(0, 12), listed.gates.length);
} finally {
  await app.close();
}
