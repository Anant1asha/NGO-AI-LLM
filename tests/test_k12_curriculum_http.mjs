import { loadK12CurriculumIntoPwa, renderK12ArenaLauncherCard } from "../Aasha-AI/aasha-student-pwa/src/app.js";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildServer } from "../Aasha-AI/server/server.js";
import { PRECACHE_ASSETS } from "../Aasha-AI/aasha-student-pwa/sw.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // 1. Fetch K-12 curriculum index
  const idxRes = await fetch(`${base}/api/k12-curriculum`);
  assert.equal(idxRes.status, 200);
  const idxJson = await idxRes.json();
  assert.equal(idxJson.status, "ok");
  assert.equal(idxJson.total_chapters, 16);
  assert.equal(idxJson.all_passed, true);
  assert.deepEqual(idxJson.grades_covered, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);

  // 2. Serve prototype-grade offline HTML5 Arena bundle for Class 6 Fractions
  const htmlRes = await fetch(`${base}/hitl-arena/NCERT-G06-MATH-FRACTIONS`);
  assert.equal(htmlRes.status, 200);
  const ctype = htmlRes.headers.get("content-type") || "";
  assert.ok(ctype.length > 0);
  const body = await htmlRes.text();
  assert.ok(body.includes("aasha-mission-map"));
  assert.ok(body.includes("aasha-word-panel"));
  assert.ok(body.includes("__TEAS_LOG"));
  assert.ok(!body.includes("Maths · Class 8 · Ch 11"));

  // 3. Negative checks: invalid ID (400) & missing chapter (404)
  const bad400 = await fetch(`${base}/hitl-arena/..%2Fetc`);
  assert.equal(bad400.status, 400);

  const bad404 = await fetch(`${base}/hitl-arena/NCERT-G99-MISSING`);
  assert.equal(bad404.status, 404);

  // 4. Student PWA E2E: loadK12CurriculumIntoPwa -> launch G10 bundle
  const pwaRes = await loadK12CurriculumIntoPwa(fetch, base);
  assert.equal(pwaRes.ok, true);
  assert.equal(pwaRes.chapters.length, 16);
  assert.ok(pwaRes.html.includes('id="k12-arena-launcher-card"'));
  assert.ok(pwaRes.html.includes('/hitl-arena/NCERT-G10-SCI-ELECTRICITY'));
  const g10Res = await fetch(`${base}/hitl-arena/NCERT-G10-SCI-ELECTRICITY`);
  assert.equal(g10Res.status, 200);
  const g10Body = await g10Res.text();
  assert.ok(g10Body.includes("AASHA_PERSEUS"));
  assert.ok(g10Body.includes("aasha-perseus-num-input"));

  // 5. Verify sw_cache_manifest.json and sw.js register K-12 curriculum & HITL arena routes
  const swManifestPath = path.join(repoRoot, "Aasha-AI/aasha-student-pwa/src/sw_cache_manifest.json");
  const swManifest = JSON.parse(fs.readFileSync(swManifestPath, "utf-8"));
  const k12IndexPath = path.join(repoRoot, "HITL_REVIEW_QUEUE/K12_CURRICULUM_INDEX.json");
  const k12Index = JSON.parse(fs.readFileSync(k12IndexPath, "utf-8"));
  const expectedRoutes = [
    "/api/k12-curriculum",
    ...k12Index.chapters.map((ch) => `/hitl-arena/${ch.chapter_id}`)
  ];
  assert.ok(Array.isArray(swManifest.k12_curriculum_routes), "sw_cache_manifest.json must include k12_curriculum_routes");
  assert.ok(swManifest.k12_curriculum_routes.includes("/api/k12-curriculum"));
  assert.ok(swManifest.k12_curriculum_routes.includes("/hitl-arena/NCERT-G06-MATH-FRACTIONS"));
  for (const route of expectedRoutes) {
    assert.ok(swManifest.k12_curriculum_routes.includes(route), `sw_cache_manifest.json missing route ${route}`);
    assert.ok(PRECACHE_ASSETS.includes(route), `sw.js PRECACHE_ASSETS missing route ${route}`);
  }

  console.log("✅ K-12 Curriculum Index & Offline Arena Serving HTTP Test PASSED (5/5)");
} finally {
  await app.close();
}
