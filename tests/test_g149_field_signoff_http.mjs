import assert from "node:assert/strict";
import {
  attachFieldSignoffHandlers,
  buildFieldSignoffSummary,
  flushOfflineFieldSignoffQueue,
  renderFieldSignoffCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildFieldSignoffSummary({
  facilitatorId: "FAC-19",
  centerId: "CTR-19",
  kitId: "USB-KIT-19",
});
assert.equal(summary.ok, true);

const cardHtml = renderFieldSignoffCard(summary);
assert.ok(cardHtml.includes("<form id=\"field-signoff-ledger-form\""));
assert.ok(cardHtml.includes("id=\"field-signoff-ledger-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("field-signoff-ledger-card"));

// 2. Live Fastify HTTP + negative 400/404 + full G131->G148->G149 signoff + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing fields
  const bad400 = await fetch(`${base}/api/center/field-deployment-signoff`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ facilitatorId: "", centerId: "CTR-19", kitId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G146-G148 chain
  const bad404 = await fetch(`${base}/api/center/field-deployment-signoff`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ facilitatorId: "FAC-99", centerId: "CTR-MISSING-99", kitId: "USB-MISSING-99" }),
  });
  assert.equal(bad404.status, 404);

  // Seed G131-G148 for CTR-19 / DIST-GBN-19
  assert.equal((await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-19", studentId: "STU-G149-01", sessionDate: "2026-12-01", attendanceStatus: "PRESENT" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-19", studentId: "STU-G149-01", streakDays: 7 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G149-01", centerId: "CTR-19", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G149-01", centerId: "CTR-19", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-19" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-19" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-19", centerIds: ["CTR-19"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/attendance-to-board-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-19", centerId: "CTR-19", studentId: "STU-G149-01" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ graphId: "OG-FRACTIONS-19", centerId: "CTR-19", nodeIds: ["N1_PARTS", "N2_EQUIV"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G149-01", graphId: "OG-FRACTIONS-19", centerId: "CTR-19", masteredNodes: ["N1_PARTS"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G149-01", graphId: "OG-FRACTIONS-19", centerId: "CTR-19" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G149-01", graphId: "OG-FRACTIONS-19", centerId: "CTR-19" }),
  })).status, 200);
  const pktRes = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-19" }),
  });
  const pkt = await pktRes.json();
  assert.equal((await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      receiverNodeId: "DIST-GBN-19",
      centerId: "CTR-19",
      payloadGzipB64: pkt.payloadGzipB64,
      expectedDeltaSha256: pkt.delta_packet_sha256,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/solar-p2p-sync-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-19", receiverNodeId: "DIST-GBN-19" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/release/dec2026-mvp-gate`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      releaseTag: "MVP-2026-12-31-RC1",
      districtId: "DIST-GBN-19",
      centerId: "CTR-19",
      maxHtmlBytes: 6737167,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/cold-boot-kit-manifest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-19",
      centerId: "CTR-19",
      districtId: "DIST-GBN-19",
      targetDeviceTier: "SMARTPHONE_5G_4GB",
      bundleFiles: [{ name: "Fractions_v5.html", sizeBytes: 6737167 }],
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/cold-boot-self-check`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-19",
      centerId: "CTR-19",
      ramMb: 4096,
      sqliteOk: true,
      swPrecacheOk: true,
    }),
  })).status, 200);

  // Execute G149 Field-Deployment Sign-Off
  const r149 = await fetch(`${base}/api/center/field-deployment-signoff`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      facilitatorId: "FAC-19",
      centerId: "CTR-19",
      kitId: "USB-KIT-19",
    }),
  });
  assert.equal(r149.status, 200);
  const signoff = await r149.json();
  assert.equal(signoff.offlineOnly, true);
  assert.equal(signoff.deploymentStatus, "FIELD_READY_SIGNED_OFF");
  assert.equal(signoff.signoff_sha256.length, 64);

  // Fetch centre signoffs
  const getRes = await fetch(`${base}/api/center/CTR-19/field-deployment-signoffs`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.signoffs.length >= 1);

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
      if (id === "field-signoff-ledger-form") {
        return {
          elements: {
            facilitatorId: { value: "FAC-19" },
            centerId: { value: "CTR-19" },
            kitId: { value: "USB-KIT-19" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "field-signoff-ledger-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "field-signoff-ledger-status") return statusEl;
      return null;
    },
  };

  attachFieldSignoffHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_field_signoff_queue") || "[]").length, 1);

  const flushed = await flushOfflineFieldSignoffQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_field_signoff_queue") || "[]").length, 0);

  console.log("G149_FIELD_SIGNOFF_HTTP_PASS", signoff.signoff_sha256.slice(0, 12), listed.signoffs.length);
} finally {
  await app.close();
}
