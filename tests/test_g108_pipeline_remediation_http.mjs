import assert from "node:assert/strict";
import {
  attachStudioRemediationCompileHandlers,
  buildStudioRemediationCompileSummary,
  flushOfflineStudioCompileQueue,
  renderStudioRemediationCompileCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildStudioRemediationCompileSummary({
  exportId: "REM-CTR-03-CH07",
  centerId: "CTR-G108-01",
  chapterId: "NCERT-G06-MATH-CH07",
  hotspotNodes: ["G6_CH07_N4_LIKE_UNLIKE_ADD"],
});
assert.equal(summary.ok, true);

const cardHtml = renderStudioRemediationCompileCard(summary);
assert.ok(cardHtml.includes("<form id=\"studio-remediation-compile-form\""));
assert.ok(cardHtml.includes("id=\"studio-compile-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("studio-remediation-compile-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty hotspotNodes
  const badRes = await fetch(`${base}/api/studio/compile-remediation-html5`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      exportId: "REM-CTR-03-CH07",
      centerId: "CTR-G108-01",
      chapterId: "NCERT-G06-MATH-CH07",
      hotspotNodes: [],
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid compile
  const postRes = await fetch(`${base}/api/studio/compile-remediation-html5`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      exportId: "REM-CTR-03-CH07",
      centerId: "CTR-G108-01",
      chapterId: "NCERT-G06-MATH-CH07",
      hotspotNodes: ["G6_CH07_N4_LIKE_UNLIKE_ADD", "G6_CH07_N5_EQUIV_FRAC"],
    }),
  });
  assert.equal(postRes.status, 200);
  const compiled = await postRes.json();
  assert.equal(compiled.under20MiB, true);
  assert.equal(compiled.zeroExternalUrls, true);
  assert.ok(compiled.compiled_sha256.length > 32);

  // List compiled packs
  const getRes = await fetch(`${base}/api/studio/CTR-G108-01/compiled-remediation-packs`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.packs.length >= 1);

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
      if (id === "studio-remediation-compile-form") {
        return {
          elements: {
            exportId: { value: "REM-CTR-03-CH11" },
            centerId: { value: "CTR-G108-01" },
            chapterId: { value: "NCERT-G07-MATH-CH11" },
            hotspotNodesCsv: { value: "G7_CH11_N1_PERIMETER" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "studio-compile-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "studio-remediation-compile-status") return statusEl;
      return null;
    },
  };

  attachStudioRemediationCompileHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_studio_compile_queue") || "[]").length, 1);

  const flushed = await flushOfflineStudioCompileQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_studio_compile_queue") || "[]").length, 0);

  console.log("G108_STUDIO_COMPILE_HTTP_PASS", compiled.compiled_sha256.slice(0, 12), listed.packs.length);
} finally {
  await app.close();
}
