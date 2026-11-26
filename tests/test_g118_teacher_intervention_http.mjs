import assert from "node:assert/strict";
import {
  attachTeacherInterventionHandlers,
  buildTeacherInterventionSummary,
  flushOfflineTeacherInterventionQueue,
  renderTeacherCohortDashboard,
  renderTeacherInterventionDispatchCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildTeacherInterventionSummary({
  districtId: "UP-GBN-01",
  targetNodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
  districtAvgScorePct: 72.5,
  fluencyTier: "DISTRICT_FLUENCY_WATCH",
});
assert.equal(summary.ok, true);
assert.equal(summary.actionMode, "ACTION_REQUIRED_REMEDIATION_WORKSHEET");

const cardHtml = renderTeacherInterventionDispatchCard(summary);
assert.ok(cardHtml.includes("<form id=\"teacher-intervention-dispatch-form\""));
assert.ok(cardHtml.includes("id=\"teacher-intervention-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("teacher-intervention-dispatch-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: invalid fluencyTier
  const badRes = await fetch(`${base}/api/district/teacher-intervention-dispatch`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "UP-GBN-01",
      targetNodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
      districtAvgScorePct: 72.5,
      fluencyTier: "UNKNOWN_TIER",
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid dispatch save
  const postRes = await fetch(`${base}/api/district/teacher-intervention-dispatch`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "UP-GBN-01",
      targetNodeId: "G6_CH07_N4_LIKE_UNLIKE_ADD",
      districtAvgScorePct: 72.5,
      fluencyTier: "DISTRICT_FLUENCY_WATCH",
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.actionMode, "ACTION_REQUIRED_REMEDIATION_WORKSHEET");
  assert.equal(created.offlineOnly, true);
  assert.ok(created.intervention_sha256.length > 32);

  // Fetch district interventions
  const getRes = await fetch(`${base}/api/district/UP-GBN-01/teacher-interventions`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.dispatches.length >= 1);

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
      if (id === "teacher-intervention-dispatch-form") {
        return {
          elements: {
            districtId: { value: "UP-GBN-01" },
            targetNodeId: { value: "G6_CH07_N4_LIKE_UNLIKE_ADD" },
            districtAvgScorePct: { value: "74.0" },
            fluencyTier: { value: "DISTRICT_FLUENCY_WATCH" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "teacher-intervention-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "teacher-intervention-status") return statusEl;
      return null;
    },
  };

  attachTeacherInterventionHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_teacher_intervention_queue") || "[]").length, 1);

  const flushed = await flushOfflineTeacherInterventionQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_teacher_intervention_queue") || "[]").length, 0);

  console.log("G118_TEACHER_INTERVENTION_HTTP_PASS", created.intervention_sha256.slice(0, 12), listed.dispatches.length);
} finally {
  await app.close();
}
