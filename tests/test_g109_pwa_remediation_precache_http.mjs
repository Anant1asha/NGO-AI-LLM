import assert from "node:assert/strict";
import {
  attachStudentPwaPrecacheHandlers,
  buildStudentPwaPrecacheSummary,
  flushOfflineStudentPrecacheQueue,
  renderStudentPwaPrecacheCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildStudentPwaPrecacheSummary({ centerId: "CTR-G109-01", studentId: "STU-G109-01", packCount: 2 });
assert.equal(summary.ok, true);

const cardHtml = renderStudentPwaPrecacheCard(summary);
assert.ok(cardHtml.includes("<form id=\"student-pwa-precache-form\""));
assert.ok(cardHtml.includes("id=\"student-precache-flush-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("student-pwa-precache-card"));

// 2. Live Fastify HTTP + negative 404/400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 404: center with no compiled packs
  const missRes = await fetch(`${base}/api/student/remediation-precache-sync`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-NONE-999", studentId: "STU-G109-01" }),
  });
  assert.equal(missRes.status, 404);

  // Seed compiled pack via G108
  await fetch(`${base}/api/studio/compile-remediation-html5`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      exportId: "REM-G109-CH07",
      centerId: "CTR-G109-01",
      chapterId: "NCERT-G06-MATH-CH07",
      hotspotNodes: ["G6_CH07_N4_LIKE_UNLIKE_ADD"],
    }),
  });

  // Valid precache sync
  const syncRes = await fetch(`${base}/api/student/remediation-precache-sync`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G109-01", studentId: "STU-G109-01" }),
  });
  assert.equal(syncRes.status, 200);
  const synced = await syncRes.json();
  assert.ok(synced.packCount >= 1);
  assert.ok(synced.precache_sha256.length > 32);

  // GET precache status
  const statusRes = await fetch(`${base}/api/student/STU-G109-01/remediation-precache-status`);
  assert.equal(statusRes.status, 200);
  const statusData = await statusRes.json();
  assert.ok(statusData.receipts.length >= 1);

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
      if (id === "student-pwa-precache-form") {
        return {
          elements: {
            centerId: { value: "CTR-G109-01" },
            studentId: { value: "STU-G109-02" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "student-precache-flush-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "student-pwa-precache-status") return statusEl;
      return null;
    },
  };

  attachStudentPwaPrecacheHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_student_precache_queue") || "[]").length, 1);

  const flushed = await flushOfflineStudentPrecacheQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_student_precache_queue") || "[]").length, 0);

  console.log("G109_PWA_PRECACHE_HTTP_PASS", synced.precache_sha256.slice(0, 12), synced.packCount);
} finally {
  await app.close();
}
