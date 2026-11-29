import assert from "node:assert/strict";
import {
  attachAttendanceE2EHandlers,
  buildAttendanceE2ECertSummary,
  flushOfflineAttendanceE2EQueue,
  renderAttendanceE2ECertCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildAttendanceE2ECertSummary({
  studentId: "STU-G134-01",
  centerId: "CTR-04",
  streakDays: 7,
  sevaXpAwarded: 105,
});
assert.equal(summary.ok, true);

const cardHtml = renderAttendanceE2ECertCard(summary);
assert.ok(cardHtml.includes("<form id=\"attendance-e2e-cert-form\""));
assert.ok(cardHtml.includes("id=\"attendance-e2e-cert-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("attendance-e2e-cert-card"));

// 2. Live Fastify HTTP + negative 400/404 + full G131->G132->G133->G134 E2E flow + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing/invalid fields
  const bad400 = await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "", centerId: "CTR-04", streakDays: 0 }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: valid format but upstream G131/G132/G133 records do not exist
  const bad404 = await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-MISSING-99",
      centerId: "CTR-04",
      streakDays: 7,
      sevaXpAwarded: 105,
    }),
  });
  assert.equal(bad404.status, 404);

  // Seed G131 check-in
  const r131 = await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-04",
      studentId: "STU-G134-01",
      sessionDate: "2026-11-29",
      attendanceStatus: "PRESENT",
    }),
  });
  assert.equal(r131.status, 200);

  // Seed G132 streak award
  const r132 = await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-04",
      studentId: "STU-G134-01",
      streakDays: 7,
    }),
  });
  assert.equal(r132.status, 200);

  // Seed G133 parent digest
  const r133 = await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G134-01",
      centerId: "CTR-04",
      streakDays: 7,
      sevaXpAwarded: 105,
    }),
  });
  assert.equal(r133.status, 200);

  // Execute G134 E2E certification
  const r134 = await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G134-01",
      centerId: "CTR-04",
      streakDays: 7,
      sevaXpAwarded: 105,
    }),
  });
  assert.equal(r134.status, 200);
  const cert = await r134.json();
  assert.equal(cert.offlineOnly, true);
  assert.equal(cert.chainedStages.length, 4);
  assert.ok(cert.e2e_attendance_audit_sha256.length === 64);

  // Fetch center E2E certifications
  const getRes = await fetch(`${base}/api/center/CTR-04/attendance-e2e-certifications`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.certifications.length >= 1);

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
      if (id === "attendance-e2e-cert-form") {
        return {
          elements: {
            studentId: { value: "STU-G134-01" },
            centerId: { value: "CTR-04" },
            streakDays: { value: "7" },
            sevaXpAwarded: { value: "105" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "attendance-e2e-cert-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "attendance-e2e-cert-status") return statusEl;
      return null;
    },
  };

  attachAttendanceE2EHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_attendance_e2e_queue") || "[]").length, 1);

  const flushed = await flushOfflineAttendanceE2EQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_attendance_e2e_queue") || "[]").length, 0);

  console.log("G134_ATTENDANCE_E2E_HTTP_PASS", cert.e2e_attendance_audit_sha256.slice(0, 12), listed.certifications.length);
} finally {
  await app.close();
}
