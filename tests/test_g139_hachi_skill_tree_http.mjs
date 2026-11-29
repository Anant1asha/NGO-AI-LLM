import assert from "node:assert/strict";
import {
  attachHachiSkillTreeHandlers,
  buildHachiSkillTreeSummary,
  flushOfflineHachiSkillTreeQueue,
  renderHachiSkillTreeCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildHachiSkillTreeSummary({
  graphId: "OG-FRACTIONS-01",
  centerId: "CTR-09",
  nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD"],
});
assert.equal(summary.ok, true);

const cardHtml = renderHachiSkillTreeCard(summary);
assert.ok(cardHtml.includes("<form id=\"hachi-og-skill-form\""));
assert.ok(cardHtml.includes("id=\"hachi-og-skill-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("hachi-og-skill-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty graphId or nodeIds
  const bad400 = await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ graphId: "", centerId: "CTR-09", nodeIds: [] }),
  });
  assert.equal(bad400.status, 400);

  // Valid Hachi .og skill-tree index save
  const r139 = await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      graphId: "OG-FRACTIONS-01",
      centerId: "CTR-09",
      nodeIds: ["N1_PARTS", "N2_EQUIV", "N3_ADD"],
    }),
  });
  assert.equal(r139.status, 200);
  const idx = await r139.json();
  assert.equal(idx.offlineOnly, true);
  assert.equal(idx.nodeCount, 3);
  assert.equal(idx.index_sha256.length, 64);

  // Fetch centre indexes
  const getRes = await fetch(`${base}/api/curriculum/CTR-09/hachi-og-indexes`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.indexes.length >= 1);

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
      if (id === "hachi-og-skill-form") {
        return {
          elements: {
            graphId: { value: "OG-FRACTIONS-02" },
            centerId: { value: "CTR-09" },
            nodeIds: { value: "N1_RATIO,N2_PERCENT" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "hachi-og-skill-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "hachi-og-skill-status") return statusEl;
      return null;
    },
  };

  attachHachiSkillTreeHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_hachi_og_queue") || "[]").length, 1);

  const flushed = await flushOfflineHachiSkillTreeQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_hachi_og_queue") || "[]").length, 0);

  console.log("G139_HACHI_OG_HTTP_PASS", idx.index_sha256.slice(0, 12), listed.indexes.length);
} finally {
  await app.close();
}
