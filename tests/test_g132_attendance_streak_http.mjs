import assert from "node:assert/strict";
import {
  attachAttendanceStreakHandlers,
  buildAttendanceStreakSummary,
  flushOfflineAttendanceStreakQueue,
  renderAttendanceStreakSevaCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildAttendanceStreakSummary({
  centerId: "CTR-03",
  studentId: "STU-G132-01",
  streakDays: 7,
});
assert.equal(summary.ok, true);
assert.equal(summary.sevaXpAwarded, 105);

const cardHtml = renderAttendanceStreakSevaCard(summary);
assert.ok(cardHtml.includes("<form id=\"attendance-streak-seva-form\""));
assert.ok(cardHtml.includes("id=\"attendance-streak-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("attendance-streak-seva-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: streakDays <= 0
  const badRes = await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-03", studentId: "STU-G132-01", streakDays: 0 }),
  });
  assert.equal(badRes.status, 400);

  // Valid streak XP award
  const postRes = await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      studentId: "STU-G132-01",
      streakDays: 7,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.sevaXpAwarded, 105);
  assert.equal(created.streakTier, "ATTENDANCE_STREAK_GOLD");
  assert.ok(created.streak_award_sha256.length > 32);

  // Fetch student streak awards
  const getRes = await fetch(`${base}/api/student/STU-G132-01/attendance-streak-seva-xp`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.awards.length >= 1);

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
      if (id === "attendance-streak-seva-form") {
        return {
          elements: {
            centerId: { value: "CTR-03" },
            studentId: { value: "STU-G132-02" },
            streakDays: { value: "5" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "attendance-streak-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "attendance-streak-status") return statusEl;
      return null;
    },
  };

  attachAttendanceStreakHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_attendance_streak_queue") || "[]").length, 1);

  const flushed = await flushOfflineAttendanceStreakQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_attendance_streak_queue") || "[]").length, 0);

  console.log("G132_ATTENDANCE_STREAK_HTTP_PASS", created.streak_award_sha256.slice(0, 12), listed.awards.length);
} finally {
  await app.close();
}
