import assert from "node:assert/strict";
import {
  attachWeeklySwE2EHandlers,
  buildWeeklySwE2ESummary,
  flushOfflineWeeklySwE2EQueue,
  renderTeacherCohortDashboard,
  renderWeeklySwE2EAuditCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildWeeklySwE2ESummary({
  centerId: "CTR-03",
  weekId: "2026-W48",
  studentId: "STU-G130-01",
});
assert.equal(summary.ok, true);

const cardHtml = renderWeeklySwE2EAuditCard(summary);
assert.ok(cardHtml.includes("<form id=\"weekly-sw-e2e-form\""));
assert.ok(cardHtml.includes("id=\"weekly-sw-e2e-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("weekly-sw-e2e-card"));

// 2. Live Fastify HTTP + negative 400 + cross-table SQLite audit + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing centerId
  const badRes = await fetch(`${base}/api/teacher/weekly-sw-e2e-audit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", weekId: "2026-W48", studentId: "STU-G130-01" }),
  });
  assert.equal(badRes.status, 400);

  // Valid cross-table audit save
  const postRes = await fetch(`${base}/api/teacher/weekly-sw-e2e-audit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      weekId: "2026-W48",
      studentId: "STU-G130-01",
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.equal(created.zeroExternalUrls, true);
  assert.ok(created.sw_e2e_sha256.length > 32);

  // Fetch centre weekly SW E2E audits
  const getRes = await fetch(`${base}/api/teacher/CTR-03/weekly-sw-e2e-audits`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.audits.length >= 1);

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
      if (id === "weekly-sw-e2e-form") {
        return {
          elements: {
            centerId: { value: "CTR-03" },
            weekId: { value: "2026-W48" },
            studentId: { value: "STU-G130-02" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "weekly-sw-e2e-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "weekly-sw-e2e-status") return statusEl;
      return null;
    },
  };

  attachWeeklySwE2EHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_weekly_sw_e2e_queue") || "[]").length, 1);

  const flushed = await flushOfflineWeeklySwE2EQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_weekly_sw_e2e_queue") || "[]").length, 0);

  console.log("G130_WEEKLY_SW_E2E_HTTP_PASS", created.sw_e2e_sha256.slice(0, 12), listed.audits.length);
} finally {
  await app.close();
}
