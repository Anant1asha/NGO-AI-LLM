import assert from "node:assert/strict";
import {
  attachColdBootSelfCheckHandlers,
  buildColdBootSelfCheckSummary,
  flushOfflineColdBootSelfCheckQueue,
  renderColdBootSelfCheckCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildColdBootSelfCheckSummary({
  kitId: "USB-KIT-18",
  centerId: "CTR-18",
  ramMb: 4096,
});
assert.equal(summary.ok, true);

const cardHtml = renderColdBootSelfCheckCard(summary);
assert.ok(cardHtml.includes("<form id=\"cold-boot-self-check-form\""));
assert.ok(cardHtml.includes("id=\"cold-boot-self-check-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("cold-boot-self-check-card"));

// 2. Live Fastify HTTP + negative 400/404 + full G131->G147->G148 self-check + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: low RAM < 4096 MB
  const bad400 = await fetch(`${base}/api/center/cold-boot-self-check`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-18",
      centerId: "CTR-18",
      ramMb: 2048,
      sqliteOk: true,
      swPrecacheOk: true,
    }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G147 manifest
  const bad404 = await fetch(`${base}/api/center/cold-boot-self-check`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-MISSING-99",
      centerId: "CTR-MISSING-99",
      ramMb: 4096,
      sqliteOk: true,
      swPrecacheOk: true,
    }),
  });
  assert.equal(bad404.status, 404);

  // Seed G131-G147 for CTR-18 / DIST-GBN-18
  assert.equal((await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-18", studentId: "STU-G148-01", sessionDate: "2026-12-01", attendanceStatus: "PRESENT" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-18", studentId: "STU-G148-01", streakDays: 7 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G148-01", centerId: "CTR-18", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G148-01", centerId: "CTR-18", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-18" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-18" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-18", centerIds: ["CTR-18"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/attendance-to-board-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-18", centerId: "CTR-18", studentId: "STU-G148-01" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ graphId: "OG-FRACTIONS-18", centerId: "CTR-18", nodeIds: ["N1_PARTS", "N2_EQUIV"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G148-01", graphId: "OG-FRACTIONS-18", centerId: "CTR-18", masteredNodes: ["N1_PARTS"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G148-01", graphId: "OG-FRACTIONS-18", centerId: "CTR-18" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G148-01", graphId: "OG-FRACTIONS-18", centerId: "CTR-18" }),
  })).status, 200);
  const pktRes = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-18" }),
  });
  const pkt = await pktRes.json();
  assert.equal((await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      receiverNodeId: "DIST-GBN-18",
      centerId: "CTR-18",
      payloadGzipB64: pkt.payloadGzipB64,
      expectedDeltaSha256: pkt.delta_packet_sha256,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/solar-p2p-sync-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-18", receiverNodeId: "DIST-GBN-18" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/release/dec2026-mvp-gate`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      releaseTag: "MVP-2026-12-31-RC1",
      districtId: "DIST-GBN-18",
      centerId: "CTR-18",
      maxHtmlBytes: 6737167,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/cold-boot-kit-manifest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-18",
      centerId: "CTR-18",
      districtId: "DIST-GBN-18",
      targetDeviceTier: "SMARTPHONE_5G_4GB",
      bundleFiles: [{ name: "Fractions_v5.html", sizeBytes: 6737167 }],
    }),
  })).status, 200);

  // Execute G148 Cold-Boot Self-Check
  const r148 = await fetch(`${base}/api/center/cold-boot-self-check`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-18",
      centerId: "CTR-18",
      ramMb: 4096,
      sqliteOk: true,
      swPrecacheOk: true,
    }),
  });
  assert.equal(r148.status, 200);
  const rcpt = await r148.json();
  assert.equal(rcpt.offlineOnly, true);
  assert.equal(rcpt.checkStatus, "COLD_BOOT_HEALTHY");
  assert.equal(rcpt.self_check_sha256.length, 64);

  // Fetch centre self-checks
  const getRes = await fetch(`${base}/api/center/CTR-18/cold-boot-self-checks`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.checks.length >= 1);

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
      if (id === "cold-boot-self-check-form") {
        return {
          elements: {
            kitId: { value: "USB-KIT-18" },
            centerId: { value: "CTR-18" },
            ramMb: { value: "4096" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "cold-boot-self-check-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "cold-boot-self-check-status") return statusEl;
      return null;
    },
  };

  attachColdBootSelfCheckHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_cold_boot_self_check_queue") || "[]").length, 1);

  const flushed = await flushOfflineColdBootSelfCheckQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_cold_boot_self_check_queue") || "[]").length, 0);

  console.log("G148_COLD_BOOT_SELF_CHECK_HTTP_PASS", rcpt.self_check_sha256.slice(0, 12), listed.checks.length);
} finally {
  await app.close();
}
