import assert from "node:assert/strict";
import {
  attachOgWorksheetHandlers,
  buildOgRemediationWorksheetSummary,
  flushOfflineOgWorksheetQueue,
  renderOgRemediationWorksheetCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildOgRemediationWorksheetSummary({
  studentId: "STU-G141-01",
  graphId: "OG-FRACTIONS-11",
  centerId: "CTR-11",
});
assert.equal(summary.ok, true);

const cardHtml = renderOgRemediationWorksheetCard(summary);
assert.ok(cardHtml.includes("<form id=\"og-remediation-worksheet-form\""));
assert.ok(cardHtml.includes("id=\"og-remediation-worksheet-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("og-remediation-worksheet-card"));

// 2. Live Fastify HTTP + negative 400/404 + G139->G140->G141 flow + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing fields
  const bad400 = await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "", graphId: "", centerId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: no G140 trace found
  const bad404 = await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-MISSING-99", graphId: "OG-FRACTIONS-11", centerId: "CTR-11" }),
  });
  assert.equal(bad404.status, 404);

  // Seed G139 + G140
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      graphId: "OG-FRACTIONS-11",
      centerId: "CTR-11",
      nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD", "N4_WORD"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G141-01",
      graphId: "OG-FRACTIONS-11",
      centerId: "CTR-11",
      masteredNodes: ["N1_PARTS", "N2_EQUIV"],
    }),
  })).status, 200);

  // Execute G141 worksheet generation
  const r141 = await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G141-01",
      graphId: "OG-FRACTIONS-11",
      centerId: "CTR-11",
    }),
  });
  assert.equal(r141.status, 200);
  const ws = await r141.json();
  assert.equal(ws.offlineOnly, true);
  assert.equal(ws.targetNode, "N3_ADD");
  assert.ok(ws.promptHi.includes("अभ्यास पत्रक"));
  assert.equal(ws.worksheet_sha256.length, 64);

  // Fetch student worksheets
  const getRes = await fetch(`${base}/api/student/STU-G141-01/og-remediation-worksheets`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.worksheets.length >= 1);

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
      if (id === "og-remediation-worksheet-form") {
        return {
          elements: {
            studentId: { value: "STU-G141-01" },
            graphId: { value: "OG-FRACTIONS-11" },
            centerId: { value: "CTR-11" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "og-remediation-worksheet-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "og-remediation-worksheet-status") return statusEl;
      return null;
    },
  };

  attachOgWorksheetHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_og_worksheet_queue") || "[]").length, 1);

  const flushed = await flushOfflineOgWorksheetQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_og_worksheet_queue") || "[]").length, 0);

  console.log("G141_OG_WORKSHEET_HTTP_PASS", ws.worksheet_sha256.slice(0, 12), listed.worksheets.length);
} finally {
  await app.close();
}
