import assert from "node:assert/strict";
import {
  attachTeacherRemediationExportHandlers,
  buildTeacherRemediationExportSummary,
  flushOfflineRemediationExportQueue,
  renderTeacherCohortDashboard,
  renderTeacherRemediationExportCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildTeacherRemediationExportSummary({
  dispatchId: "DISP-GBN-CTR03-2026-W47",
  centerId: "CTR-G104-01",
  chapterId: "NCERT-G06-MATH-CH07",
  hotspotNodes: ["G6_CH07_N4_LIKE_UNLIKE_ADD"],
});
assert.equal(summary.ok, true);

const cardHtml = renderTeacherRemediationExportCard(summary);
assert.ok(cardHtml.includes("<form id=\"teacher-remediation-export-form\""));
assert.ok(cardHtml.includes("id=\"teacher-remediation-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("teacher-remediation-export-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite export + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty hotspotNodes
  const badRes = await fetch(`${base}/api/teacher/remediation-export-from-dispatch`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      dispatchId: "DISP-GBN-CTR03-2026-W47",
      centerId: "CTR-G104-01",
      chapterId: "NCERT-G06-MATH-CH07",
      hotspotNodes: [],
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid export
  const postRes = await fetch(`${base}/api/teacher/remediation-export-from-dispatch`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      dispatchId: "DISP-GBN-CTR03-2026-W47",
      centerId: "CTR-G104-01",
      chapterId: "NCERT-G06-MATH-CH07",
      hotspotNodes: ["G6_CH07_N4_LIKE_UNLIKE_ADD", "G6_CH07_N5_EQUIV_FRAC"],
    }),
  });
  assert.equal(postRes.status, 200);
  const exported = await postRes.json();
  assert.equal(exported.exerciseCount, 2);
  assert.ok(exported.export_sha256.length > 32);

  // List exports
  const getRes = await fetch(`${base}/api/teacher/CTR-G104-01/remediation-exports`);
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
      if (id === "teacher-remediation-export-form") {
        return {
          elements: {
            dispatchId: { value: "DISP-GBN-CTR03-2026-W47" },
            centerId: { value: "CTR-G104-01" },
            chapterId: { value: "NCERT-G07-MATH-CH11" },
            hotspotNodesCsv: { value: "G7_CH11_N1_PERIMETER" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "teacher-remediation-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "teacher-remediation-export-status") return statusEl;
      return null;
    },
  };

  attachTeacherRemediationExportHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_remediation_export_queue") || "[]").length, 1);

  const flushed = await flushOfflineRemediationExportQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_remediation_export_queue") || "[]").length, 0);

  console.log("G104_REMEDIATION_EXPORT_HTTP_PASS", exported.export_sha256.slice(0, 12), listed.exports.length);
} finally {
  await app.close();
}
