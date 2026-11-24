import assert from "node:assert/strict";
import {
  attachStudentRemediationCompletionHandlers,
  buildStudentRemediationCompletionSummary,
  flushOfflineStudentRemediationQueue,
  renderStudentRemediationCompletionCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildStudentRemediationCompletionSummary({
  studentId: "STU-G105-01",
  exportId: "REM-CTR-03-CH07",
  nodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
  postScorePct: 88,
});
assert.equal(summary.ok, true);
assert.equal(summary.masteryCleared, true);

const cardHtml = renderStudentRemediationCompletionCard(summary);
assert.ok(cardHtml.includes("<form id=\"student-remediation-completion-form\""));
assert.ok(cardHtml.includes("id=\"student-remediation-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("student-remediation-completion-card"));

// 2. Live Fastify HTTP + negative 400/409 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
const runTag = Date.now();
try {
  // Negative 400: score > 100
  const badRes = await fetch(`${base}/api/student/remediation-completion`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: `STU-G105-${runTag}`,
      exportId: "REM-CTR-03-CH07",
      nodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
      postScorePct: 120,
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid completion
  const postRes = await fetch(`${base}/api/student/remediation-completion`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: `STU-G105-${runTag}`,
      exportId: "REM-CTR-03-CH07",
      nodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
      postScorePct: 88,
      attempts: 1,
    }),
  });
  assert.equal(postRes.status, 200);
  const saved = await postRes.json();
  assert.equal(saved.masteryCleared, true);
  assert.ok(saved.completion_sha256.length > 32);

  // Negative 409: duplicate completion
  const dupRes = await fetch(`${base}/api/student/remediation-completion`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: `STU-G105-${runTag}`,
      exportId: "REM-CTR-03-CH07",
      nodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
      postScorePct: 92,
      attempts: 1,
    }),
  });
  assert.equal(dupRes.status, 409);

  // Fetch student completions
  const getRes = await fetch(`${base}/api/student/STU-G105-${runTag}/remediation-completions`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.clearedCount >= 1);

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
      if (id === "student-remediation-completion-form") {
        return {
          elements: {
            studentId: { value: `STU-G105-Q-${runTag}` },
            exportId: { value: "REM-CTR-03-CH07" },
            nodeId: { value: "G6_CH07_N5_EQUIV_FRAC" },
            postScorePct: { value: "91" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "student-remediation-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "student-remediation-completion-status") return statusEl;
      return null;
    },
  };

  attachStudentRemediationCompletionHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_student_remediation_queue") || "[]").length, 1);

  const flushed = await flushOfflineStudentRemediationQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_student_remediation_queue") || "[]").length, 0);

  console.log("G105_REMEDIATION_COMPLETION_HTTP_PASS", saved.completion_sha256.slice(0, 12), listed.clearedCount);
} finally {
  await app.close();
}
