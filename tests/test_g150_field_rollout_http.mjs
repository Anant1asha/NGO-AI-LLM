import assert from "node:assert/strict";
import {
  attachFieldRolloutHandlers,
  buildFieldRolloutSummary,
  flushOfflineFieldRolloutQueue,
  renderFieldRolloutCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildFieldRolloutSummary({
  districtId: "DIST-GBN-20",
  releaseTag: "MVP-2026-12-31-RC1",
  centerIds: ["CTR-20"],
});
assert.equal(summary.ok, true);

const cardHtml = renderFieldRolloutCard(summary);
assert.ok(cardHtml.includes("<form id=\"field-rollout-cert-form\""));
assert.ok(cardHtml.includes("id=\"field-rollout-cert-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("field-rollout-cert-card"));

// 2. Live Fastify HTTP + negative 400/404 + full G131->G149->G150 rollout cert + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty fields
  const bad400 = await fetch(`${base}/api/district/field-rollout-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "", releaseTag: "", centerIds: [] }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: centres with zero G149 sign-offs
  const bad404 = await fetch(`${base}/api/district/field-rollout-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-20", releaseTag: "MVP-2026-12-31-RC1", centerIds: ["CTR-MISSING-99"] }),
  });
  assert.equal(bad404.status, 404);

  // Seed G131-G149 for CTR-20 / DIST-GBN-20
  assert.equal((await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-20", studentId: "STU-G150-01", sessionDate: "2026-12-02", attendanceStatus: "PRESENT" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-20", studentId: "STU-G150-01", streakDays: 7 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G150-01", centerId: "CTR-20", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G150-01", centerId: "CTR-20", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-20" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-20" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-20", centerIds: ["CTR-20"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/attendance-to-board-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-20", centerId: "CTR-20", studentId: "STU-G150-01" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ graphId: "OG-FRACTIONS-20", centerId: "CTR-20", nodeIds: ["N1_PARTS", "N2_EQUIV"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G150-01", graphId: "OG-FRACTIONS-20", centerId: "CTR-20", masteredNodes: ["N1_PARTS"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G150-01", graphId: "OG-FRACTIONS-20", centerId: "CTR-20" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G150-01", graphId: "OG-FRACTIONS-20", centerId: "CTR-20" }),
  })).status, 200);
  const pktRes = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-20" }),
  });
  const pkt = await pktRes.json();
  assert.equal((await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      receiverNodeId: "DIST-GBN-20",
      centerId: "CTR-20",
      payloadGzipB64: pkt.payloadGzipB64,
      expectedDeltaSha256: pkt.delta_packet_sha256,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/solar-p2p-sync-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-20", receiverNodeId: "DIST-GBN-20" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/release/dec2026-mvp-gate`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      releaseTag: "MVP-2026-12-31-RC1",
      districtId: "DIST-GBN-20",
      centerId: "CTR-20",
      maxHtmlBytes: 6737167,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/cold-boot-kit-manifest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-20",
      centerId: "CTR-20",
      districtId: "DIST-GBN-20",
      targetDeviceTier: "SMARTPHONE_5G_4GB",
      bundleFiles: [{ name: "Fractions_v5.html", sizeBytes: 6737167 }],
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/cold-boot-self-check`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-20",
      centerId: "CTR-20",
      ramMb: 4096,
      sqliteOk: true,
      swPrecacheOk: true,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/field-deployment-signoff`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      facilitatorId: "FAC-20",
      centerId: "CTR-20",
      kitId: "USB-KIT-20",
    }),
  })).status, 200);

  // Execute G150 District Field Rollout Cert
  const r150 = await fetch(`${base}/api/district/field-rollout-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "DIST-GBN-20",
      releaseTag: "MVP-2026-12-31-RC1",
      centerIds: ["CTR-20"],
    }),
  });
  assert.equal(r150.status, 200);
  const cert = await r150.json();
  assert.equal(cert.offlineOnly, true);
  assert.equal(cert.rolloutStatus, "DISTRICT_ROLLOUT_CERTIFIED");
  assert.equal(cert.centreCount, 1);
  assert.equal(cert.rollout_cert_sha256.length, 64);

  // Fetch district rollout certs
  const getRes = await fetch(`${base}/api/district/DIST-GBN-20/field-rollout-certs`);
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
      if (id === "field-rollout-cert-form") {
        return {
          elements: {
            districtId: { value: "DIST-GBN-20" },
            releaseTag: { value: "MVP-2026-12-31-RC1" },
            centerIds: { value: "CTR-20" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "field-rollout-cert-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "field-rollout-cert-status") return statusEl;
      return null;
    },
  };

  attachFieldRolloutHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_field_rollout_queue") || "[]").length, 1);

  const flushed = await flushOfflineFieldRolloutQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_field_rollout_queue") || "[]").length, 0);

  console.log("G150_FIELD_ROLLOUT_HTTP_PASS", cert.rollout_cert_sha256.slice(0, 12), listed.certs.length);
} finally {
  await app.close();
}
