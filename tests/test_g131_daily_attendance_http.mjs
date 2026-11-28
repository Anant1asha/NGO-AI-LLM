import assert from "node:assert/strict";
import {
  attachAttendanceCheckinHandlers,
  buildAttendanceCheckinSummary,
  flushOfflineAttendanceCheckinQueue,
  renderAttendanceQrCheckinCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildAttendanceCheckinSummary({
  centerId: "CTR-03",
  studentId: "STU-G131-01",
  sessionDate: "2026-11-28",
  attendanceStatus: "PRESENT",
});
assert.equal(summary.ok, true);

const cardHtml = renderAttendanceQrCheckinCard(summary);
assert.ok(cardHtml.includes("<form id=\"attendance-qr-checkin-form\""));
assert.ok(cardHtml.includes("id=\"attendance-qr-checkin-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("attendance-qr-checkin-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: invalid attendanceStatus
  const badRes = await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-03", studentId: "STU-G131-01", sessionDate: "2026-11-28", attendanceStatus: "BAD" }),
  });
  assert.equal(badRes.status, 400);

  // Valid attendance check-in
  const postRes = await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      studentId: "STU-G131-01",
      sessionDate: "2026-11-28",
      attendanceStatus: "PRESENT",
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.attendanceStatus, "PRESENT");
  assert.equal(created.offlineOnly, true);
  assert.ok(created.checkin_sha256.length > 32);

  // Fetch centre attendance check-ins
  const getRes = await fetch(`${base}/api/teacher/CTR-03/attendance-qr-checkins`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.checkins.length >= 1);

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
      if (id === "attendance-qr-checkin-form") {
        return {
          elements: {
            centerId: { value: "CTR-03" },
            studentId: { value: "STU-G131-02" },
            sessionDate: { value: "2026-11-28" },
            attendanceStatus: { value: "LATE" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "attendance-qr-checkin-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "attendance-qr-checkin-status") return statusEl;
      return null;
    },
  };

  attachAttendanceCheckinHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_attendance_qr_queue") || "[]").length, 1);

  const flushed = await flushOfflineAttendanceCheckinQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_attendance_qr_queue") || "[]").length, 0);

  console.log("G131_ATTENDANCE_QR_HTTP_PASS", created.checkin_sha256.slice(0, 12), listed.checkins.length);
} finally {
  await app.close();
}
