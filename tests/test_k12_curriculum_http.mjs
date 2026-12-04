import {
  K12_GRADE_BANDS,
  buildHitlReviewPayload,
  filterK12ChaptersByBand,
  loadK12CurriculumIntoPwa,
  renderK12ArenaLauncherCard
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildServer } from "../Aasha-AI/server/server.js";
import { K12_HITL_ARENA_ROUTES, PRECACHE_ASSETS } from "../Aasha-AI/aasha-student-pwa/sw.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

const NEW_G11_G12_ROUTES = [
  "/hitl-arena/NCERT-G11-PHY-KINEMATICS",
  "/hitl-arena/NCERT-G11-MATH-TRIGONOMETRY",
  "/hitl-arena/NCERT-G12-MATH-CALCULUS",
  "/hitl-arena/NCERT-G12-CS-ALGORITHMS"
];

const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // 1. Fetch K-12 curriculum index
  const idxRes = await fetch(`${base}/api/k12-curriculum`);
  assert.equal(idxRes.status, 200);
  const idxJson = await idxRes.json();
  assert.equal(idxJson.status, "ok");
  assert.equal(idxJson.total_chapters, 20);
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

  // 4. Student PWA E2E: loadK12CurriculumIntoPwa -> launch G10 bundle & verify grade-band filter UI
  const pwaRes = await loadK12CurriculumIntoPwa(fetch, base);
  assert.equal(pwaRes.ok, true);
  assert.equal(pwaRes.chapters.length, 20);
  assert.ok(pwaRes.html.includes('id="k12-arena-launcher-card"'));
  assert.ok(pwaRes.html.includes('/hitl-arena/NCERT-G10-SCI-ELECTRICITY'));
  assert.ok(pwaRes.html.includes('id="k12-chapter-count-badge"'));
  assert.ok(pwaRes.html.includes('id="k12-perseus-badge"'));
  for (const band of K12_GRADE_BANDS) {
    assert.ok(pwaRes.html.includes(`data-band="${band.id}"`), `Missing filter pill for ${band.id}`);
    assert.ok(pwaRes.html.includes(band.label), `Missing filter pill label ${band.label}`);
  }

  // Verify zero external URLs when apiBase is empty + default PENDING hitlStatus badge
  const offlineHtml = renderK12ArenaLauncherCard(pwaRes.chapters, "");
  assert.ok(!offlineHtml.includes("http://") && !offlineHtml.includes("https://"), "Launcher card must have zero external URLs");
  assert.ok(offlineHtml.includes('class="k12-hitl-status-badge"'), "Launcher card must render hitlStatus badge");
  assert.ok(offlineHtml.includes('data-hitl-status="PENDING"'), "Default hitlStatus badge must be PENDING");

  // Verify APPROVED, NEEDS_REVISION, and default PENDING hitlStatus badges + buildHitlReviewPayload
  const hitlChapters = [
    { chapter_id: "NCERT-G06-MATH-FRACTIONS", grade: 6, topic: "Fractions", tier: "TIER_1", hitlStatus: "APPROVED" },
    { chapter_id: "NCERT-G07-SCI-ELECTRIC", grade: 7, topic: "Electric Circuits", tier: "TIER_1", hitlStatus: "NEEDS_REVISION" },
    { chapter_id: "NCERT-G08-MATH-COMPARING-QUANTITIES", grade: 8, topic: "Comparing Quantities", tier: "TIER_1" }
  ];
  const hitlHtml = renderK12ArenaLauncherCard(hitlChapters, "");
  assert.ok(!hitlHtml.includes("http://") && !hitlHtml.includes("https://"), "HITL launcher card must have zero external URLs");
  assert.ok(hitlHtml.includes('data-hitl-status="APPROVED"') && hitlHtml.includes(">APPROVED<"), "Must render APPROVED badge");
  assert.ok(hitlHtml.includes('data-hitl-status="NEEDS_REVISION"') && hitlHtml.includes(">NEEDS_REVISION<"), "Must render NEEDS_REVISION badge");
  assert.ok(hitlHtml.includes('data-hitl-status="PENDING"') && hitlHtml.includes(">PENDING<"), "Must render PENDING default badge");

  const hitlPayload = buildHitlReviewPayload("NCERT-G06-MATH-FRACTIONS", "reviewer-01", "APPROVED", "Offline sign-off");
  assert.equal(hitlPayload.chapterId, "NCERT-G06-MATH-FRACTIONS");
  assert.equal(hitlPayload.reviewerId, "reviewer-01");
  assert.equal(hitlPayload.decision, "APPROVED");
  assert.equal(hitlPayload.notes, "Offline sign-off");
  assert.equal(hitlPayload.offlineQueued, true);
  assert.equal(hitlPayload.syncTarget, "/api/hitl-arena/reviews");

  // Verify grade-band filtering logic across all 4 bands + new G11-G12 chapters
  assert.equal(filterK12ChaptersByBand(pwaRes.chapters, "G1-G5").every((c) => c.grade >= 1 && c.grade <= 5), true);
  assert.equal(filterK12ChaptersByBand(pwaRes.chapters, "G6-G8").every((c) => c.grade >= 6 && c.grade <= 8), true);
  assert.equal(filterK12ChaptersByBand(pwaRes.chapters, "G9-G10").every((c) => c.grade >= 9 && c.grade <= 10), true);
  const seniorChapters = filterK12ChaptersByBand(pwaRes.chapters, "G11-G12");
  assert.equal(seniorChapters.length, 6);
  assert.equal(seniorChapters.every((c) => c.grade >= 11 && c.grade <= 12), true);

  const seniorHtml = renderK12ArenaLauncherCard(pwaRes.chapters, "", "G11-G12");
  assert.ok(seniorHtml.includes("6 / 20 Chapters"));
  assert.ok(seniorHtml.includes("/hitl-arena/NCERT-G11-PHY-KINEMATICS"));
  assert.ok(seniorHtml.includes("/hitl-arena/NCERT-G12-CS-ALGORITHMS"));
  assert.ok(!seniorHtml.includes("/hitl-arena/NCERT-G01-MATH-COUNT"));

  const g10Res = await fetch(`${base}/hitl-arena/NCERT-G10-SCI-ELECTRICITY`);
  assert.equal(g10Res.status, 200);
  const g10Body = await g10Res.text();
  assert.ok(g10Body.includes("AASHA_PERSEUS"));
  assert.ok(g10Body.includes("aasha-perseus-num-input"));

  // 5. Verify sw_cache_manifest.json and sw.js register K-12 curriculum & HITL arena routes (including 4 new G11-G12 routes)
  const swManifestPath = path.join(repoRoot, "Aasha-AI/aasha-student-pwa/src/sw_cache_manifest.json");
  const swManifest = JSON.parse(fs.readFileSync(swManifestPath, "utf-8"));
  const k12IndexPath = path.join(repoRoot, "HITL_REVIEW_QUEUE/K12_CURRICULUM_INDEX.json");
  const k12Index = JSON.parse(fs.readFileSync(k12IndexPath, "utf-8"));
  const expectedRoutes = [
    "/api/k12-curriculum",
    "/api/hitl-arena/reviews",
    ...k12Index.chapters.map((ch) => `/hitl-arena/${ch.chapter_id}`),
    ...NEW_G11_G12_ROUTES
  ];
  assert.ok(Array.isArray(swManifest.k12_curriculum_routes), "sw_cache_manifest.json must include k12_curriculum_routes");
  assert.ok(swManifest.k12_curriculum_routes.includes("/api/k12-curriculum"));
  assert.ok(swManifest.k12_curriculum_routes.includes("/api/hitl-arena/reviews"), "sw_cache_manifest.json missing /api/hitl-arena/reviews");
  assert.ok(PRECACHE_ASSETS.includes("/api/hitl-arena/reviews"), "sw.js PRECACHE_ASSETS missing /api/hitl-arena/reviews");
  assert.ok(swManifest.k12_curriculum_routes.includes("/hitl-arena/NCERT-G06-MATH-FRACTIONS"));
  for (const route of expectedRoutes) {
    assert.ok(swManifest.k12_curriculum_routes.includes(route), `sw_cache_manifest.json missing route ${route}`);
    assert.ok(PRECACHE_ASSETS.includes(route), `sw.js PRECACHE_ASSETS missing route ${route}`);
  }
  for (const route of NEW_G11_G12_ROUTES) {
    assert.ok(K12_HITL_ARENA_ROUTES.includes(route), `sw.js K12_HITL_ARENA_ROUTES missing route ${route}`);
  }

  console.log("✅ K-12 Curriculum Index & Offline Arena Serving HTTP Test PASSED (5/5)");
} finally {
  await app.close();
}
