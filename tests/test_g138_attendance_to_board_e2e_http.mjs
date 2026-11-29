import assert from "node:assert/strict";
import {
  attachFullChainCertHandlers,
  buildAttendanceToBoardCertSummary,
  flushOfflineFullChainCertQueue,
  renderAttendanceToBoardCertCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildAttendanceToBoardCertSummary({
  districtId: "DIST-GBN-01",
  centerId: "CTR-08",
  studentId: "STU-G138-01",
});
assert.equal(summary.ok, true);

const cardHtml = renderAttendanceToBoardCertCard(summary);
assert.ok(cardHtml.includes("<form id=\"attendance-to-board-cert-form\""));
assert.ok(cardHtml.includes("id=\"attendance-to-board-cert-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("attendance-to-board-cert-card"));

// 2. Live Fastify HTTP + negative 400/404 + full G131->G138 flow + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing fields
  const bad400 = await fetch(`${base}/api/district/attendance-to-board-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "", centerId: "CTR-08", studentId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing upstream G134-G137 chain
  const bad404 = await fetch(`${base}/api/district/attendance-to-board-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-MISSING-99", centerId: "CTR-08", studentId: "STU-MISSING-99" }),
  });
  assert.equal(bad404.status, 404);

  // Seed complete G131 -> G137 chain
  assert.equal((await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-08", studentId: "STU-G138-01", sessionDate: "2026-11-30", attendanceStatus: "PRESENT" }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-08", studentId: "STU-G138-01", streakDays: 7 }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G138-01", centerId: "CTR-08", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G138-01", centerId: "CTR-08", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-08" }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-08" }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-08", centerIds: ["CTR-08"] }),
  })).status, 200);

  // Execute G138 full-chain certification
  const r138 = await fetch(`${base}/api/district/attendance-to-board-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-08", centerId: "CTR-08", studentId: "STU-G138-01" }),
  });
  assert.equal(r138.status, 200);
  const fullCert = await r138.json();
  assert.equal(fullCert.offlineOnly, true);
  assert.equal(fullCert.chainedStages.length, 8);
  assert.equal(fullCert.full_chain_cert_sha256.length, 64);

  // Fetch district full-chain certs
  const getRes = await fetch(`${base}/api/district/DIST-GBN-08/attendance-to-board-certs`);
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
      if (id === "attendance-to-board-cert-form") {
        return {
          elements: {
            districtId: { value: "DIST-GBN-08" },
            centerId: { value: "CTR-08" },
            studentId: { value: "STU-G138-01" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "attendance-to-board-cert-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "attendance-to-board-cert-status") return statusEl;
      return null;
    },
  };

  attachFullChainCertHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_full_chain_cert_queue") || "[]").length, 1);

  const flushed = await flushOfflineFullChainCertQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_full_chain_cert_queue") || "[]").length, 0);

  console.log("G138_FULL_CHAIN_HTTP_PASS", fullCert.full_chain_cert_sha256.slice(0, 12), listed.certs.length);
} finally {
  await app.close();
}
