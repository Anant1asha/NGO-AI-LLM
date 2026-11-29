import assert from "node:assert/strict";
import {
  attachCentreExportHandlers,
  buildCentreAttendanceExportSummary,
  flushOfflineCentreExportQueue,
  renderCentreAttendanceExportCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildCentreAttendanceExportSummary({ centerId: "CTR-05" });
assert.equal(summary.ok, true);

const cardHtml = renderCentreAttendanceExportCard(summary);
assert.ok(cardHtml.includes("<form id=\"centre-attendance-export-form\""));
assert.ok(cardHtml.includes("id=\"centre-attendance-export-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("centre-attendance-export-card"));

// 2. Live Fastify HTTP + negative 400/404 + full G131->G132->G133->G134->G135 export flow + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty centerId
  const bad400 = await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: centre with zero certified E2E records
  const bad404 = await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-EMPTY-99" }),
  });
  assert.equal(bad404.status, 404);

  // Seed G131 -> G132 -> G133 -> G134 for CTR-05
  const r131 = await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-05",
      studentId: "STU-G135-01",
      sessionDate: "2026-11-29",
      attendanceStatus: "PRESENT",
    }),
  });
  assert.equal(r131.status, 200);

  const r132 = await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-05", studentId: "STU-G135-01", streakDays: 7 }),
  });
  assert.equal(r132.status, 200);

  const r133 = await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G135-01", centerId: "CTR-05", streakDays: 7, sevaXpAwarded: 105 }),
  });
  assert.equal(r133.status, 200);

  const r134 = await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G135-01", centerId: "CTR-05", streakDays: 7, sevaXpAwarded: 105 }),
  });
  assert.equal(r134.status, 200);

  // Execute G135 cohort export
  const r135 = await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-05" }),
  });
  assert.equal(r135.status, 200);
  const exp = await r135.json();
  assert.equal(exp.offlineOnly, true);
  assert.ok(exp.recordCount >= 1);
  assert.ok(exp.csvPayload.includes("cert_id,student_id,center_id,streak_days,seva_xp_awarded,e2e_attendance_audit_sha256"));
  assert.ok(exp.csvPayload.includes("STU-G135-01"));
  assert.equal(exp.export_sha256.length, 64);

  // Fetch centre exports
  const getRes = await fetch(`${base}/api/center/CTR-05/attendance-cohort-exports`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.exports.length >= 1);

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
      if (id === "centre-attendance-export-form") {
        return {
          elements: { centerId: { value: "CTR-05" } },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "centre-attendance-export-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "centre-attendance-export-status") return statusEl;
      return null;
    },
  };

  attachCentreExportHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_centre_export_queue") || "[]").length, 1);

  const flushed = await flushOfflineCentreExportQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_centre_export_queue") || "[]").length, 0);

  console.log("G135_CENTRE_EXPORT_HTTP_PASS", exp.export_sha256.slice(0, 12), listed.exports.length);
} finally {
  await app.close();
}
