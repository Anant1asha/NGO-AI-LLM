import assert from "node:assert/strict";
import {
  attachOgE2EHandlers,
  buildOgCurriculumE2ESummary,
  flushOfflineOgE2EQueue,
  renderOgCurriculumE2ECard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildOgCurriculumE2ESummary({
  studentId: "STU-G142-01",
  graphId: "OG-FRACTIONS-12",
  centerId: "CTR-12",
});
assert.equal(summary.ok, true);

const cardHtml = renderOgCurriculumE2ECard(summary);
assert.ok(cardHtml.includes("<form id=\"og-curriculum-e2e-form\""));
assert.ok(cardHtml.includes("id=\"og-curriculum-e2e-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("og-curriculum-e2e-card"));

// 2. Live Fastify HTTP + negative 400/404 + G139->G140->G141->G142 flow + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty fields
  const bad400 = await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "", graphId: "", centerId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G139-G141 chain
  const bad404 = await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-MISSING-99", graphId: "OG-FRACTIONS-12", centerId: "CTR-12" }),
  });
  assert.equal(bad404.status, 404);

  // Seed G139 -> G140 -> G141
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      graphId: "OG-FRACTIONS-12",
      centerId: "CTR-12",
      nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD", "N4_WORD"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G142-01",
      graphId: "OG-FRACTIONS-12",
      centerId: "CTR-12",
      masteredNodes: ["N1_PARTS", "N2_EQUIV"],
    }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G142-01",
      graphId: "OG-FRACTIONS-12",
      centerId: "CTR-12",
    }),
  })).status, 200);

  // Execute G142 E2E certification
  const r142 = await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G142-01",
      graphId: "OG-FRACTIONS-12",
      centerId: "CTR-12",
    }),
  });
  assert.equal(r142.status, 200);
  const cert = await r142.json();
  assert.equal(cert.offlineOnly, true);
  assert.equal(cert.chainedStages.length, 4);
  assert.equal(cert.og_e2e_audit_sha256.length, 64);

  // Fetch centre audits
  const getRes = await fetch(`${base}/api/center/CTR-12/og-curriculum-e2e-audits`);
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
      if (id === "og-curriculum-e2e-form") {
        return {
          elements: {
            studentId: { value: "STU-G142-01" },
            graphId: { value: "OG-FRACTIONS-12" },
            centerId: { value: "CTR-12" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "og-curriculum-e2e-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "og-curriculum-e2e-status") return statusEl;
      return null;
    },
  };

  attachOgE2EHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_og_e2e_queue") || "[]").length, 1);

  const flushed = await flushOfflineOgE2EQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_og_e2e_queue") || "[]").length, 0);

  console.log("G142_OG_E2E_HTTP_PASS", cert.og_e2e_audit_sha256.slice(0, 12), listed.audits.length);
} finally {
  await app.close();
}
