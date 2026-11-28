import assert from "node:assert/strict";
import {
  attachParentAttendanceHandlers,
  buildParentAttendanceDigestSummary,
  flushOfflineParentAttendanceQueue,
  renderParentAttendanceDigestCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildParentAttendanceDigestSummary({
  studentId: "STU-G133-01",
  centerId: "CTR-03",
  streakDays: 7,
  sevaXpAwarded: 105,
});
assert.equal(summary.ok, true);

const cardHtml = renderParentAttendanceDigestCard(summary);
assert.ok(cardHtml.includes("<form id=\"parent-attendance-digest-form\""));
assert.ok(cardHtml.includes("id=\"parent-attendance-digest-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("parent-attendance-digest-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: streakDays <= 0
  const badRes = await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G133-01", centerId: "CTR-03", streakDays: 0, sevaXpAwarded: 105 }),
  });
  assert.equal(badRes.status, 400);

  // Valid digest save
  const postRes = await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G133-01",
      centerId: "CTR-03",
      streakDays: 7,
      sevaXpAwarded: 105,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.ok(created.attendance_digest_sha256.length > 32);

  // Fetch student attendance digests
  const getRes = await fetch(`${base}/api/parent/STU-G133-01/attendance-streak-digests`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.digests.length >= 1);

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
      if (id === "parent-attendance-digest-form") {
        return {
          elements: {
            studentId: { value: "STU-G133-02" },
            centerId: { value: "CTR-03" },
            streakDays: { value: "5" },
            sevaXpAwarded: { value: "75" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "parent-attendance-digest-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "parent-attendance-digest-status") return statusEl;
      return null;
    },
  };

  attachParentAttendanceHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_parent_attendance_queue") || "[]").length, 1);

  const flushed = await flushOfflineParentAttendanceQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_parent_attendance_queue") || "[]").length, 0);

  console.log("G133_PARENT_ATTENDANCE_HTTP_PASS", created.attendance_digest_sha256.slice(0, 12), listed.digests.length);
} finally {
  await app.close();
}
