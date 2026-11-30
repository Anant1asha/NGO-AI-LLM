import assert from "node:assert/strict";
import {
  attachHachiMasteryHandlers,
  buildHachiMasteryTraceSummary,
  flushOfflineHachiMasteryQueue,
  renderHachiMasteryTraceCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildHachiMasteryTraceSummary({
  studentId: "STU-G140-01",
  graphId: "OG-FRACTIONS-10",
  centerId: "CTR-10",
  masteredNodes: ["N1_PARTS"],
});
assert.equal(summary.ok, true);

const cardHtml = renderHachiMasteryTraceCard(summary);
assert.ok(cardHtml.includes("<form id=\"hachi-og-mastery-form\""));
assert.ok(cardHtml.includes("id=\"hachi-og-mastery-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("hachi-og-mastery-card"));

// 2. Live Fastify HTTP + negative 400/404 + G139->G140 trace + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing fields
  const bad400 = await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "", graphId: "", centerId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: unindexed graphId
  const bad404 = await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G140-01",
      graphId: "OG-UNINDEXED-99",
      centerId: "CTR-10",
      masteredNodes: ["N1_PARTS"],
    }),
  });
  assert.equal(bad404.status, 404);

  // Seed G139 .og index first
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      graphId: "OG-FRACTIONS-10",
      centerId: "CTR-10",
      nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD", "N4_WORD"],
    }),
  })).status, 200);

  // Execute G140 mastery trace
  const r140 = await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G140-01",
      graphId: "OG-FRACTIONS-10",
      centerId: "CTR-10",
      masteredNodes: ["N1_PARTS", "N2_EQUIV"],
    }),
  });
  assert.equal(r140.status, 200);
  const trace = await r140.json();
  assert.equal(trace.offlineOnly, true);
  assert.equal(trace.masteryPct, 50);
  assert.equal(trace.nextNode, "N3_ADD");
  assert.equal(trace.trace_sha256.length, 64);

  // Fetch student mastery traces
  const getRes = await fetch(`${base}/api/student/STU-G140-01/hachi-og-mastery-traces`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.traces.length >= 1);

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
      if (id === "hachi-og-mastery-form") {
        return {
          elements: {
            studentId: { value: "STU-G140-01" },
            graphId: { value: "OG-FRACTIONS-10" },
            centerId: { value: "CTR-10" },
            masteredNodes: { value: "N1_PARTS,N2_EQUIV,N3_ADD" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "hachi-og-mastery-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "hachi-og-mastery-status") return statusEl;
      return null;
    },
  };

  attachHachiMasteryHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_hachi_mastery_queue") || "[]").length, 1);

  const flushed = await flushOfflineHachiMasteryQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_hachi_mastery_queue") || "[]").length, 0);

  console.log("G140_HACHI_MASTERY_HTTP_PASS", trace.trace_sha256.slice(0, 12), listed.traces.length);
} finally {
  await app.close();
}
