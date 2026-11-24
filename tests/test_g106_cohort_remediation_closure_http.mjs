import assert from "node:assert/strict";
import {
  attachTeacherCohortClosureHandlers,
  buildTeacherCohortClosureSummary,
  flushOfflineCohortClosureQueue,
  renderTeacherCohortClosureCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildTeacherCohortClosureSummary({
  exportId: "REM-CTR-03-CH07",
  centerId: "CTR-G106-01",
  minClearancePct: 75,
});
assert.equal(summary.ok, true);

const cardHtml = renderTeacherCohortClosureCard(summary);
assert.ok(cardHtml.includes("<form id=\"teacher-cohort-closure-form\""));
assert.ok(cardHtml.includes("id=\"teacher-closure-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("teacher-cohort-closure-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite closure + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
const runTag = Date.now();
try {
  // Seed a completion from G105 so G106 aggregates real SQLite rows
  await fetch(`${base}/api/student/remediation-completion`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: `STU-G106-${runTag}`,
      exportId: `REM-G106-${runTag}`,
      nodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
      postScorePct: 90,
      attempts: 1,
    }),
  });

  // Negative 400: missing centerId
  const badRes = await fetch(`${base}/api/teacher/remediation-cohort-closure`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ exportId: `REM-G106-${runTag}`, centerId: "" }),
  });
  assert.equal(badRes.status, 400);

  // Evaluate closure
  const closeRes = await fetch(`${base}/api/teacher/remediation-cohort-closure`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      exportId: `REM-G106-${runTag}`,
      centerId: "CTR-G106-01",
      minClearancePct: 75,
    }),
  });
  assert.equal(closeRes.status, 200);
  const closed = await closeRes.json();
  assert.equal(closed.closureStatus, "COHORT_CLOSED_MASTERED");
  assert.ok(closed.closure_sha256.length > 32);

  // List closures
  const listRes = await fetch(`${base}/api/teacher/CTR-G106-01/remediation-closures`);
  assert.equal(listRes.status, 200);
  const listed = await listRes.json();
  assert.ok(listed.closedCount >= 1);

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
      if (id === "teacher-cohort-closure-form") {
        return {
          elements: {
            exportId: { value: `REM-G106-${runTag}` },
            centerId: { value: "CTR-G106-01" },
            minClearancePct: { value: "75" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "teacher-closure-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "teacher-cohort-closure-status") return statusEl;
      return null;
    },
  };

  attachTeacherCohortClosureHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_cohort_closure_queue") || "[]").length, 1);

  const flushed = await flushOfflineCohortClosureQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_cohort_closure_queue") || "[]").length, 0);

  console.log("G106_COHORT_CLOSURE_HTTP_PASS", closed.closure_sha256.slice(0, 12), listed.closedCount);
} finally {
  await app.close();
}
