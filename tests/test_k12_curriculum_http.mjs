import {
  K12_GRADE_BANDS,
  buildHitlReviewPayload,
  computeK12ReadinessStats,
  fetchLowMasteryChapters,
  fetchRemediationWorksheet,
  filterK12ChaptersByBand,
  loadHitlReviewsIntoPwa,
  loadK12CurriculumIntoPwa,
  loadK12StatsIntoPwa,
  refreshK12ReadinessStrip,
  renderHitlReviewQueuePanel,
  renderK12ArenaLauncherCard,
  renderK12ReadinessSummaryStrip,
  renderK12RemediationDrawer,
  evaluateRemediationPractice,
  submitRemediationCompletion,
  fetchStudentSevaCertificate,
  renderActiveTab,
  renderStudentSevaCertificatePreviewCard,
  renderTeacherCohortDashboard,
  wireActiveTabHandlers,
  wireHitlReviewQueueHandlers,
  wireK12ReadinessRemediationHandlers,
  wireStudentSevaCertificateHandlers,
  wireTeacherCohortDashboardHandlers
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { enqueueK12TeasTelemetry, syncRemediationCompletionsWithServer } from "../Aasha-AI/aasha-student-pwa/src/sync.js";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import os from "node:os";
const tmpDb = path.join(os.tmpdir(), `aasha_k12_test_${process.pid}_${Date.now()}.db`);
process.env.AASHA_DB_PATH = tmpDb;
const { buildServer } = await import("../Aasha-AI/server/server.js");
import { K12_HITL_ARENA_ROUTES, PRECACHE_ASSETS } from "../Aasha-AI/aasha-student-pwa/sw.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

const NEW_G11_G12_ROUTES = [
  "/hitl-arena/NCERT-G11-PHY-KINEMATICS",
  "/hitl-arena/NCERT-G11-MATH-TRIGONOMETRY",
  "/hitl-arena/NCERT-G12-MATH-CALCULUS",
  "/hitl-arena/NCERT-G12-CS-ALGORITHMS"
];

const NEW_G08_G10_ROUTES = [
  "/hitl-arena/NCERT-G08-GEO-RESOURCES",
  "/hitl-arena/NCERT-G09-ECON-PALAMPUR",
  "/hitl-arena/NCERT-G10-CHEM-ACIDS-BASES",
  "/hitl-arena/NCERT-G10-BIO-HEREDITY"
];

const NEW_FLN_ROUTES = [
  "/hitl-arena/NCERT-G01-HIN-VARNAMALA",
  "/hitl-arena/NCERT-G03-EVS-WATER",
  "/hitl-arena/NCERT-G04-MATH-MULTIPLICATION",
  "/hitl-arena/NCERT-G05-EVS-PLANTS"
];

const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // 1. Fetch K-12 curriculum index
  const idxRes = await fetch(`${base}/api/k12-curriculum`);
  assert.equal(idxRes.status, 200);
  const idxJson = await idxRes.json();
  assert.equal(idxJson.status, "ok");
  assert.equal(idxJson.total_chapters, 28);
  assert.equal(idxJson.all_passed, true);
  assert.deepEqual(idxJson.grades_covered, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);

  // 1b. Fetch K-12 curriculum stats (before reviews)
  const initialStatsRes = await fetch(`${base}/api/k12-curriculum/stats`);
  assert.equal(initialStatsRes.status, 200);
  const initialStats = await initialStatsRes.json();
  assert.equal(initialStats.status, "ok");
  assert.equal(initialStats.total_chapters, 28);
  assert.deepEqual(initialStats.grades_covered, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
  assert.equal(initialStats.grade_bands["G11-G12"], 6);
  const bandSum = Object.values(initialStats.grade_bands).reduce((acc, n) => acc + n, 0);
  assert.equal(bandSum, 28);
  assert.equal(initialStats.perseus_ready_count, 19);
  assert.deepEqual(initialStats.hitl_counts, { approved: 0, needs_revision: 0, pending: 28 });
  assert.deepEqual(initialStats.teas_telemetry, { total_events: 0, unique_students: 0, avg_score_pct: 0, perseus_accuracy_pct: 0 });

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
  assert.equal(pwaRes.chapters.length, 28);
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
  assert.ok(seniorHtml.includes("6 / 28 Chapters"));
  assert.ok(seniorHtml.includes("/hitl-arena/NCERT-G11-PHY-KINEMATICS"));
  assert.ok(seniorHtml.includes("/hitl-arena/NCERT-G12-CS-ALGORITHMS"));
  assert.ok(!seniorHtml.includes("/hitl-arena/NCERT-G01-MATH-COUNT"));

  const g10Res = await fetch(`${base}/hitl-arena/NCERT-G10-SCI-ELECTRICITY`);
  assert.equal(g10Res.status, 200);
  const g10Body = await g10Res.text();
  assert.ok(g10Body.includes("AASHA_PERSEUS"));
  assert.ok(g10Body.includes("aasha-perseus-num-input"));

  // 5. Teacher HITL Review Queue Panel: loadHitlReviewsIntoPwa, POST review, renderHitlReviewQueuePanel, wireHitlReviewQueueHandlers
  const postRevRes = await fetch(`${base}/api/hitl-arena/NCERT-G11-PHY-KINEMATICS/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      reviewerId: "teacher-anita",
      decision: "APPROVED",
      notes: "Kinematics vectors verified"
    })
  });
  assert.equal(postRevRes.status, 200);
  const postRevJson = await postRevRes.json();
  assert.equal(postRevJson.status, "ok");
  assert.equal(postRevJson.decision, "APPROVED");

  const hitlQueueRes = await loadHitlReviewsIntoPwa(fetch, base);
  assert.equal(hitlQueueRes.ok, true);
  assert.equal(hitlQueueRes.chapters.length, 28);
  assert.ok(hitlQueueRes.reviews.some((r) => r.chapterId === "NCERT-G11-PHY-KINEMATICS" && r.decision === "APPROVED"));
  const kinematicsCh = hitlQueueRes.chapters.find((c) => c.chapter_id === "NCERT-G11-PHY-KINEMATICS");
  assert.equal(kinematicsCh.hitlStatus, "APPROVED");
  assert.ok(hitlQueueRes.html.includes('id="hitl-review-queue-panel"'));
  assert.ok(hitlQueueRes.html.includes('data-chapter-id="NCERT-G11-PHY-KINEMATICS"'));
  assert.ok(hitlQueueRes.html.includes('data-hitl-status="APPROVED"'));
  assert.ok(hitlQueueRes.html.includes("teacher-anita"));
  assert.ok(hitlQueueRes.html.includes("Kinematics vectors verified"));

  // Verify summary counts, outbox badge, sync queued button & zero external URLs when apiBase is empty
  const offlineQueueHtml = renderHitlReviewQueuePanel(hitlQueueRes.chapters, hitlQueueRes.reviews, "");
  assert.ok(!offlineQueueHtml.includes("http://") && !offlineQueueHtml.includes("https://"), "HITL review queue panel must have zero external URLs when apiBase is empty");
  assert.ok(offlineQueueHtml.includes('data-approved-count="1"'), "Expected approvedCount = 1");
  assert.ok(offlineQueueHtml.includes('data-needs-revision-count="0"'), "Expected needsRevisionCount = 0");
  assert.ok(offlineQueueHtml.includes('data-pending-count="27"'), "Expected pendingCount = 27");
  assert.ok(offlineQueueHtml.includes('id="hitl-outbox-count-badge"'), "Expected #hitl-outbox-count-badge");
  assert.ok(offlineQueueHtml.includes('data-outbox-count="0"'), "Expected data-outbox-count=\"0\"");
  assert.ok(offlineQueueHtml.includes('id="hitl-sync-queued-btn"'), "Expected #hitl-sync-queued-btn");
  assert.ok(offlineQueueHtml.includes("Sync Queued Reviews"), "Expected Sync Queued Reviews button label");
  assert.ok(offlineQueueHtml.includes('class="hitl-approve-btn"'));
  assert.ok(offlineQueueHtml.includes('class="hitl-revision-btn"'));
  assert.ok(offlineQueueHtml.includes('class="hitl-notes-input"'));

  // Verify computeK12ReadinessStats (28 total chapters, G11-G12 === 6, HITL count accuracy)
  assert.equal(typeof computeK12ReadinessStats, "function", "computeK12ReadinessStats must be exported from app.js");
  const readinessStats = computeK12ReadinessStats(hitlQueueRes.chapters, hitlQueueRes.reviews);
  const readinessTotal = readinessStats.totalChapters ?? readinessStats.total_chapters;
  assert.equal(readinessTotal, 28, "Expected computeK12ReadinessStats total chapters === 28");
  const readinessBands = readinessStats.gradeBands ?? readinessStats.grade_bands;
  assert.equal(readinessBands?.["G11-G12"], 6, "Expected computeK12ReadinessStats G11-G12 === 6");
  const readinessHitl = readinessStats.hitlCounts ?? readinessStats.hitl_counts ?? readinessStats;
  assert.equal(readinessHitl.approved ?? readinessHitl.approvedCount, 1, "Expected computeK12ReadinessStats approved === 1");
  assert.equal(readinessHitl.needs_revision ?? readinessHitl.needsRevision ?? readinessHitl.needsRevisionCount, 0, "Expected computeK12ReadinessStats needs_revision === 0");
  assert.equal(readinessHitl.pending ?? readinessHitl.pendingCount, 27, "Expected computeK12ReadinessStats pending === 27");

  // Verify #k12-readiness-summary-strip in both loadHitlReviewsIntoPwa and renderHitlReviewQueuePanel
  for (const [label, html] of [
    ["loadHitlReviewsIntoPwa", hitlQueueRes.html],
    ["renderHitlReviewQueuePanel", offlineQueueHtml]
  ]) {
    assert.ok(html.includes('id="k12-readiness-summary-strip"'), `Expected #k12-readiness-summary-strip in ${label}`);
    assert.ok(html.includes('data-total-chapters="28"'), `Expected data-total-chapters="28" in ${label}`);
    for (const band of ["G1-G5", "G6-G8", "G9-G10", "G11-G12"]) {
      assert.ok(html.includes(band), `Expected grade band ${band} in ${label} #k12-readiness-summary-strip`);
    }
  }

  // Verify outbox badge count with queued reviews + zero external URLs when apiBase is empty
  const queuedSyncState = {
    hitlReviewOutbox: [
      buildHitlReviewPayload("NCERT-G12-MATH-CALCULUS", "teacher-ravi", "APPROVED", "Calculus offline sign-off"),
      buildHitlReviewPayload("NCERT-G12-CS-ALGORITHMS", "teacher-ravi", "NEEDS_REVISION", "Add sorting trace")
    ]
  };
  const queuedQueueHtml = renderHitlReviewQueuePanel(hitlQueueRes.chapters, hitlQueueRes.reviews, "", queuedSyncState);
  assert.ok(!queuedQueueHtml.includes("http://") && !queuedQueueHtml.includes("https://"), "Queued HITL review queue panel must have zero external URLs when apiBase is empty");
  assert.ok(queuedQueueHtml.includes('id="hitl-outbox-count-badge"'), "Expected #hitl-outbox-count-badge with queued reviews");
  assert.ok(queuedQueueHtml.includes('data-outbox-count="2"'), "Expected data-outbox-count=\"2\"");
  assert.ok(queuedQueueHtml.includes('id="hitl-sync-queued-btn"'), "Expected #hitl-sync-queued-btn with queued reviews");
  assert.ok(queuedQueueHtml.includes("Sync Queued Reviews"), "Expected Sync Queued Reviews button label with queued reviews");

  // Verify wireHitlReviewQueueHandlers online POST + offline fallback
  let lastCallback = null;
  let clickHandler = null;
  const mockBtn = {
    classList: { contains: (cls) => cls === "hitl-revision-btn" },
    getAttribute: (attr) => {
      if (attr === "data-chapter-id") return "NCERT-G11-MATH-TRIGONOMETRY";
      if (attr === "data-action") return "hitl-revision";
      return null;
    },
    closest: () => ({
      getAttribute: () => "NCERT-G11-MATH-TRIGONOMETRY",
      querySelector: (sel) => (sel === ".hitl-notes-input" ? { value: "Check unit circle diagram" } : null)
    }),
    addEventListener: (ev, fn) => {
      if (ev === "click") clickHandler = fn;
    }
  };
  const mockRoot = {
    getAttribute: () => "teacher-ravi",
    querySelector: () => null,
    querySelectorAll: () => [mockBtn]
  };
  const wired = wireHitlReviewQueueHandlers(mockRoot, base, fetch, (res) => {
    lastCallback = res;
  });
  assert.equal(wired, true);
  assert.equal(typeof clickHandler, "function");
  await clickHandler();
  assert.equal(lastCallback.ok, true);
  assert.equal(lastCallback.offline, false);
  assert.equal(lastCallback.decision, "NEEDS_REVISION");

  // Offline fallback check
  let offlineCallback = null;
  let offlineClickHandler = null;
  const mockOfflineBtn = {
    ...mockBtn,
    addEventListener: (ev, fn) => {
      if (ev === "click") offlineClickHandler = fn;
    }
  };
  wireHitlReviewQueueHandlers(
    { ...mockRoot, querySelectorAll: () => [mockOfflineBtn] },
    "",
    async () => {
      throw new Error("OFFLINE");
    },
    (res) => {
      offlineCallback = res;
    }
  );
  await offlineClickHandler();
  assert.equal(offlineCallback.ok, false);
  assert.equal(offlineCallback.offline, true);
  assert.equal(offlineCallback.payload.chapterId, "NCERT-G11-MATH-TRIGONOMETRY");
  assert.equal(offlineCallback.payload.decision, "NEEDS_REVISION");
  assert.equal(offlineCallback.payload.offlineQueued, true);

  // Clicking #hitl-sync-queued-btn via wireHitlReviewQueueHandlers flushes offline-queued reviews to buildServer()
  let syncClickHandler = null;
  let syncCallback = null;
  const outboxBadgeEl = {
    attrs: { "data-outbox-count": "2" },
    textContent: "Outbox: 2",
    setAttribute(k, v) {
      this.attrs[k] = String(v);
    },
    getAttribute(k) {
      return this.attrs[k] ?? null;
    }
  };
  const syncQueuedBtn = {
    id: "hitl-sync-queued-btn",
    classList: { contains: () => false },
    getAttribute: (attr) => (attr === "id" ? "hitl-sync-queued-btn" : null),
    addEventListener: (ev, fn) => {
      if (ev === "click") syncClickHandler = fn;
    }
  };
  const syncMockRoot = {
    getAttribute: () => "teacher-ravi",
    querySelector: (sel) => {
      if (sel === "#hitl-sync-queued-btn") return syncQueuedBtn;
      if (sel === "#hitl-outbox-count-badge") return outboxBadgeEl;
      return null;
    },
    querySelectorAll: (sel) => (sel && sel.includes("hitl-sync-queued-btn") ? [syncQueuedBtn] : [])
  };
  const syncWired = wireHitlReviewQueueHandlers(
    syncMockRoot,
    base,
    fetch,
    (res) => {
      syncCallback = res;
    },
    queuedSyncState
  );
  assert.equal(syncWired, true);
  assert.equal(typeof syncClickHandler, "function", "#hitl-sync-queued-btn click handler must be wired");
  await syncClickHandler();
  assert.ok(syncCallback, "Expected onUpdated callback after clicking #hitl-sync-queued-btn");
  assert.equal(syncCallback.ok, true);
  assert.equal(syncCallback.synced, 2);
  assert.equal(syncCallback.remaining, 0);
  assert.equal(queuedSyncState.hitlReviewOutbox.length, 0);

  const afterFlushRes = await fetch(`${base}/api/hitl-arena/reviews`);
  assert.equal(afterFlushRes.status, 200);
  const afterFlushJson = await afterFlushRes.json();
  assert.ok(
    afterFlushJson.reviews.some((r) => r.chapterId === "NCERT-G12-MATH-CALCULUS" && r.decision === "APPROVED"),
    "Flushed APPROVED review must be persisted on server"
  );
  assert.ok(
    afterFlushJson.reviews.some((r) => r.chapterId === "NCERT-G12-CS-ALGORITHMS" && r.decision === "NEEDS_REVISION"),
    "Flushed NEEDS_REVISION review must be persisted on server"
  );

  // Verify GET /api/k12-curriculum/stats reflects submitted reviews
  const postStatsRes = await fetch(`${base}/api/k12-curriculum/stats`);
  assert.equal(postStatsRes.status, 200);
  const postStats = await postStatsRes.json();
  assert.equal(postStats.status, "ok");
  assert.equal(postStats.total_chapters, 28);
  assert.equal(postStats.grade_bands["G11-G12"], 6);
  assert.equal(Object.values(postStats.grade_bands).reduce((acc, n) => acc + n, 0), 28);
  assert.deepEqual(postStats.hitl_counts, { approved: 2, needs_revision: 2, pending: 24 });


  assert.ok(offlineQueueHtml.includes('id="hitl-export-pack-btn"'), "Expected #hitl-export-pack-btn");
  assert.ok(offlineQueueHtml.includes("Export Signed HITL Pack"), "Expected Export Signed HITL Pack label");
  assert.ok(offlineQueueHtml.includes('id="hitl-import-pack-btn"'), "Expected #hitl-import-pack-btn");
  assert.ok(offlineQueueHtml.includes("Import Signed HITL Pack"), "Expected Import Signed HITL Pack label");
  assert.ok(offlineQueueHtml.includes('id="hitl-import-pack-input"'), "Expected #hitl-import-pack-input");

  let exportPackClick = null;
  let importPackClick = null;
  let packCallback = null;
  const packInputEl = { value: "" };
  const exportBtnEl = {
    id: "hitl-export-pack-btn",
    classList: { contains: () => false },
    getAttribute: (a) => (a === "id" ? "hitl-export-pack-btn" : null),
    addEventListener: (ev, fn) => { if (ev === "click") exportPackClick = fn; }
  };
  const importBtnEl = {
    id: "hitl-import-pack-btn",
    classList: { contains: () => false },
    getAttribute: (a) => (a === "id" ? "hitl-import-pack-btn" : null),
    addEventListener: (ev, fn) => { if (ev === "click") importPackClick = fn; }
  };
  const packMockRoot = {
    getAttribute: () => "teacher-ravi",
    querySelector: (sel) => {
      if (sel === "#hitl-export-pack-btn") return exportBtnEl;
      if (sel === "#hitl-import-pack-btn") return importBtnEl;
      if (sel === "#hitl-import-pack-input") return packInputEl;
      return null;
    },
    querySelectorAll: () => []
  };
  wireHitlReviewQueueHandlers(packMockRoot, base, fetch, (res) => { packCallback = res; }, queuedSyncState);
  assert.equal(typeof exportPackClick, "function", "#hitl-export-pack-btn handler must be wired");
  assert.equal(typeof importPackClick, "function", "#hitl-import-pack-btn handler must be wired");
  await exportPackClick();
  assert.equal(packCallback?.action, "export-pack");
  assert.equal(packCallback?.ok, true);
  assert.equal(packCallback?.verification?.valid, true);
  packInputEl.value = JSON.stringify(packCallback.pack);
  await importPackClick();
  assert.equal(packCallback?.action, "import-pack");
  assert.equal(packCallback?.ok, true);
  assert.ok(packCallback?.imported >= 1);

  // 6. Verify sw_cache_manifest.json and sw.js register K-12 curriculum & HITL arena routes (including 4 new G11-G12 routes)
  const swManifestPath = path.join(repoRoot, "Aasha-AI/aasha-student-pwa/src/sw_cache_manifest.json");
  const swManifest = JSON.parse(fs.readFileSync(swManifestPath, "utf-8"));
  const k12IndexPath = path.join(repoRoot, "HITL_REVIEW_QUEUE/K12_CURRICULUM_INDEX.json");
  const k12Index = JSON.parse(fs.readFileSync(k12IndexPath, "utf-8"));
  const expectedRoutes = [
    "/api/k12-curriculum",
    "/api/hitl-arena/reviews",
    ...k12Index.chapters.map((ch) => `/hitl-arena/${ch.chapter_id}`),
    ...NEW_G11_G12_ROUTES,
    ...NEW_G08_G10_ROUTES,
    ...NEW_FLN_ROUTES
  ];
  assert.ok(Array.isArray(swManifest.assets), "sw_cache_manifest.json missing assets array");
  if (Array.isArray(swManifest.k12_curriculum_routes)) {
    assert.ok(swManifest.k12_curriculum_routes.includes("/api/k12-curriculum"));
    assert.ok(swManifest.k12_curriculum_routes.includes("/api/hitl-arena/reviews"), "sw_cache_manifest.json missing /api/hitl-arena/reviews");
    assert.ok(swManifest.k12_curriculum_routes.includes("/hitl-arena/NCERT-G06-MATH-FRACTIONS"));
    for (const route of expectedRoutes) {
      assert.ok(swManifest.k12_curriculum_routes.includes(route), `sw_cache_manifest.json missing route ${route}`);
    }
  }
  assert.ok(PRECACHE_ASSETS.includes("/api/hitl-arena/reviews"), "sw.js PRECACHE_ASSETS missing /api/hitl-arena/reviews");
  assert.ok(PRECACHE_ASSETS.includes("/api/k12-curriculum/stats"), "sw.js PRECACHE_ASSETS missing /api/k12-curriculum/stats");
  assert.ok(PRECACHE_ASSETS.includes("/api/k12-curriculum/teas-telemetry/export-pack"), "sw.js PRECACHE_ASSETS missing /api/k12-curriculum/teas-telemetry/export-pack");
  assert.ok(PRECACHE_ASSETS.includes("/api/k12-curriculum/teas-telemetry/low-mastery"), "sw.js PRECACHE_ASSETS missing /api/k12-curriculum/teas-telemetry/low-mastery");
  for (const route of expectedRoutes) {
    assert.ok(PRECACHE_ASSETS.includes(route), `sw.js PRECACHE_ASSETS missing route ${route}`);
  }
  for (const route of [...NEW_G11_G12_ROUTES, ...NEW_G08_G10_ROUTES, ...NEW_FLN_ROUTES]) {
    assert.ok(K12_HITL_ARENA_ROUTES.includes(route), `sw.js K12_HITL_ARENA_ROUTES missing route ${route}`);
  }

  // 7. TEAS Telemetry POST & stats enrichment
  const teas1Res = await fetch(`${base}/api/k12-curriculum/NCERT-G01-HIN-VARNAMALA/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      studentId: "student-aarav",
      scorePct: 90,
      perseusCorrect: 4,
      perseusTotal: 5,
      hintsUsed: 1,
      elapsedSec: 42.5
    })
  });
  assert.equal(teas1Res.status, 200);
  const teas1 = await teas1Res.json();
  assert.equal(teas1.status, "ok");
  assert.ok(teas1.eventId && typeof teas1.eventId === "string");
  assert.equal(teas1.chapterId, "NCERT-G01-HIN-VARNAMALA");
  assert.equal(teas1.studentId, "student-aarav");
  assert.equal(teas1.scorePct, 90);
  assert.match(teas1.eventSha256, /^[a-f0-9]{64}$/);
  assert.ok(teas1.recordedAt);

  const teas2Res = await fetch(`${base}/api/k12-curriculum/NCERT-G01-HIN-VARNAMALA/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      studentId: "student-diya",
      scorePct: 70,
      perseusCorrect: 2,
      perseusTotal: 3,
      hintsUsed: 2,
      elapsedSec: 60
    })
  });
  assert.equal(teas2Res.status, 200);

  const teas3Res = await fetch(`${base}/api/k12-curriculum/NCERT-G01-HIN-VARNAMALA/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      studentId: "student-aarav",
      scorePct: 80,
      perseusCorrect: 2,
      perseusTotal: 2,
      hintsUsed: 0,
      elapsedSec: 30
    })
  });
  assert.equal(teas3Res.status, 200);

  // 400 invalid chapterId format
  const teasBadId = await fetch(`${base}/api/k12-curriculum/..%2Fetc/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ studentId: "student-aarav", scorePct: 80 })
  });
  assert.equal(teasBadId.status, 400);

  // 400 empty studentId
  const teasBadStudent = await fetch(`${base}/api/k12-curriculum/NCERT-G01-HIN-VARNAMALA/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ studentId: "   ", scorePct: 80 })
  });
  assert.equal(teasBadStudent.status, 400);

  // 400 invalid scorePct (< 0 and > 100)
  const teasBadScoreLow = await fetch(`${base}/api/k12-curriculum/NCERT-G01-HIN-VARNAMALA/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ studentId: "student-aarav", scorePct: -5 })
  });
  assert.equal(teasBadScoreLow.status, 400);

  const teasBadScoreHigh = await fetch(`${base}/api/k12-curriculum/NCERT-G01-HIN-VARNAMALA/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ studentId: "student-aarav", scorePct: 105 })
  });
  assert.equal(teasBadScoreHigh.status, 400);

  // 404 missing chapterId in K12_CURRICULUM_INDEX.json
  const teasNotFound = await fetch(`${base}/api/k12-curriculum/NCERT-G99-MISSING/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ studentId: "student-aarav", scorePct: 85 })
  });
  assert.equal(teasNotFound.status, 404);

  // Verify GET /api/k12-curriculum/stats reflects TEAS telemetry counts & accuracy
  const teasStatsRes = await fetch(`${base}/api/k12-curriculum/stats`);
  assert.equal(teasStatsRes.status, 200);
  const teasStats = await teasStatsRes.json();
  assert.deepEqual(teasStats.teas_telemetry, {
    total_events: 3,
    unique_students: 2,
    avg_score_pct: 80,
    perseus_accuracy_pct: 80
  });

  // 8. Readiness strip TEAS telemetry attributes, outbox badge, and #k12-sync-teas-btn flush
  const teasSyncState = { k12TeasOutbox: [] };
  enqueueK12TeasTelemetry(teasSyncState, {
    chapterId: "NCERT-G06-MATH-FRACTIONS",
    studentId: "student-kabir",
    scorePct: 100,
    perseusCorrect: 4,
    perseusTotal: 4,
    hintsUsed: 0,
    elapsedSec: 25
  });
  enqueueK12TeasTelemetry(teasSyncState, {
    chapterId: "NCERT-G10-SCI-ELECTRICITY",
    studentId: "student-meera",
    scorePct: 60,
    perseusCorrect: 2,
    perseusTotal: 6,
    hintsUsed: 1,
    elapsedSec: 50
  });
  assert.equal(teasSyncState.k12TeasOutbox.length, 2);

  const teasPanelHtml = renderHitlReviewQueuePanel(
    hitlQueueRes.chapters,
    hitlQueueRes.reviews,
    "",
    teasSyncState,
    teasStats
  );
  assert.ok(!teasPanelHtml.includes("http://") && !teasPanelHtml.includes("https://"), "TEAS readiness strip must have zero external URLs when apiBase is empty");
  assert.ok(teasPanelHtml.includes('id="k12-readiness-summary-strip"'), "Expected #k12-readiness-summary-strip");
  assert.ok(teasPanelHtml.includes('data-teas-events="3"'), 'Expected data-teas-events="3"');
  assert.ok(teasPanelHtml.includes('data-teas-avg-score="80"'), 'Expected data-teas-avg-score="80"');
  assert.ok(teasPanelHtml.includes('data-teas-perseus-acc="80"'), 'Expected data-teas-perseus-acc="80"');
  assert.ok(teasPanelHtml.includes('id="k12-teas-outbox-badge"'), "Expected #k12-teas-outbox-badge");
  assert.ok(teasPanelHtml.includes('data-teas-outbox-count="2"'), 'Expected data-teas-outbox-count="2"');
  assert.ok(teasPanelHtml.includes('id="k12-sync-teas-btn"'), "Expected #k12-sync-teas-btn");
  assert.ok(teasPanelHtml.includes("Sync Telemetry Outbox"), "Expected Sync Telemetry Outbox button label");

  const reloadedWithTeas = await loadHitlReviewsIntoPwa(fetch, base);
  assert.equal(reloadedWithTeas.ok, true);
  assert.ok(reloadedWithTeas.html.includes('data-teas-events="3"'));
  assert.ok(reloadedWithTeas.html.includes('data-teas-avg-score="80"'));
  assert.ok(reloadedWithTeas.html.includes('data-teas-perseus-acc="80"'));
  assert.ok(reloadedWithTeas.html.includes('id="k12-teas-outbox-badge"'));
  assert.ok(reloadedWithTeas.html.includes('data-teas-outbox-count="0"'));
  assert.ok(reloadedWithTeas.html.includes('id="k12-sync-teas-btn"'));
  assert.ok(reloadedWithTeas.html.includes("Sync Telemetry Outbox"));

  let teasSyncClickHandler = null;
  let teasSyncCallback = null;
  const teasOutboxBadgeEl = {
    attrs: { "data-teas-outbox-count": "2" },
    textContent: "TEAS Outbox: 2",
    setAttribute(k, v) {
      this.attrs[k] = String(v);
    },
    getAttribute(k) {
      return this.attrs[k] ?? null;
    }
  };
  const syncTeasBtn = {
    id: "k12-sync-teas-btn",
    classList: { contains: () => false },
    getAttribute: (attr) => (attr === "id" ? "k12-sync-teas-btn" : null),
    addEventListener: (ev, fn) => {
      if (ev === "click") teasSyncClickHandler = fn;
    }
  };
  const teasSyncMockRoot = {
    getAttribute: () => "teacher-ravi",
    querySelector: (sel) => {
      if (sel === "#k12-sync-teas-btn") return syncTeasBtn;
      if (sel === "#k12-teas-outbox-badge") return teasOutboxBadgeEl;
      return null;
    },
    querySelectorAll: (sel) => (sel && sel.includes("k12-sync-teas-btn") ? [syncTeasBtn] : [])
  };
  const teasSyncWired = wireHitlReviewQueueHandlers(
    teasSyncMockRoot,
    base,
    fetch,
    (res) => {
      teasSyncCallback = res;
    },
    teasSyncState
  );
  assert.equal(teasSyncWired, true);
  assert.equal(typeof teasSyncClickHandler, "function", "#k12-sync-teas-btn click handler must be wired");
  await teasSyncClickHandler();
  assert.ok(teasSyncCallback, "Expected onUpdated callback after clicking #k12-sync-teas-btn");
  assert.equal(teasSyncCallback.action, "sync-teas-telemetry");
  assert.equal(teasSyncCallback.ok, true);
  assert.equal(teasSyncCallback.synced, 2);
  assert.equal(teasSyncCallback.remaining, 0);
  assert.equal(teasSyncState.k12TeasOutbox.length, 0);

  const postTeasSyncStatsRes = await fetch(`${base}/api/k12-curriculum/stats`);
  assert.equal(postTeasSyncStatsRes.status, 200);
  const postTeasSyncStats = await postTeasSyncStatsRes.json();
  assert.deepEqual(postTeasSyncStats.teas_telemetry, {
    total_events: 5,
    unique_students: 4,
    avg_score_pct: 80,
    perseus_accuracy_pct: 70
  });

  // 9. TEAS Telemetry export-pack, tamper rejection, and import-pack
  const exportTeasRes = await fetch(`${base}/api/k12-curriculum/teas-telemetry/export-pack`);
  assert.equal(exportTeasRes.status, 200);
  const exportTeasPack = await exportTeasRes.json();
  assert.equal(exportTeasPack.schema_version, "aasha.k12.teas.pack.v1");
  assert.equal(exportTeasPack.center_id, "CENTER-UP-GN-01");
  assert.equal(exportTeasPack.total_events, 5);
  assert.equal(exportTeasPack.avg_score_pct, 80);
  assert.equal(exportTeasPack.events.length, 5);
  assert.match(exportTeasPack.pack_sha256, /^[a-f0-9]{64}$/);
  assert.ok(exportTeasPack.exported_at_utc);

  // Filtered export-pack by centerId and chapterId
  const filteredExportRes = await fetch(
    `${base}/api/k12-curriculum/teas-telemetry/export-pack?centerId=CENTER-UP-GN-02&chapterId=NCERT-G01-HIN-VARNAMALA`
  );
  assert.equal(filteredExportRes.status, 200);
  const filteredExportPack = await filteredExportRes.json();
  assert.equal(filteredExportPack.center_id, "CENTER-UP-GN-02");
  assert.equal(filteredExportPack.total_events, 3);
  assert.equal(filteredExportPack.avg_score_pct, 80);
  assert.ok(filteredExportPack.events.every((e) => e.chapterId === "NCERT-G01-HIN-VARNAMALA"));

  // Tamper rejection: modified payload with original pack_sha256 -> 400 INVALID_TEAS_PACK_SHA256
  const tamperedPack = {
    ...exportTeasPack,
    avg_score_pct: 99,
  };
  const tamperRes = await fetch(`${base}/api/k12-curriculum/teas-telemetry/import-pack`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(tamperedPack),
  });
  assert.equal(tamperRes.status, 400);
  const tamperJson = await tamperRes.json();
  assert.equal(tamperJson.error, "INVALID_TEAS_PACK_SHA256");

  // Valid import-pack
  const importTeasRes = await fetch(`${base}/api/k12-curriculum/teas-telemetry/import-pack`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(exportTeasPack),
  });
  assert.equal(importTeasRes.status, 200);
  const importTeasJson = await importTeasRes.json();
  assert.equal(importTeasJson.status, "ok");
  assert.equal(importTeasJson.imported, 5);
  assert.equal(importTeasJson.verified_sha256, exportTeasPack.pack_sha256);

  // 10. Readiness strip signed TEAS pack export/import UI & wireHitlReviewQueueHandlers wiring
  assert.ok(!teasPanelHtml.includes("http://") && !teasPanelHtml.includes("https://"), "Readiness strip TEAS pack controls must have zero external URLs when apiBase is empty");
  assert.ok(teasPanelHtml.includes('id="k12-export-teas-pack-btn"'), "Expected #k12-export-teas-pack-btn in #k12-readiness-summary-strip");
  assert.ok(teasPanelHtml.includes("Export Signed TEAS Pack"), "Expected Export Signed TEAS Pack button label");
  assert.ok(teasPanelHtml.includes('id="k12-import-teas-pack-btn"'), "Expected #k12-import-teas-pack-btn in #k12-readiness-summary-strip");
  assert.ok(teasPanelHtml.includes("Import Signed TEAS Pack"), "Expected Import Signed TEAS Pack button label");
  assert.ok(teasPanelHtml.includes('id="k12-import-teas-pack-input"'), "Expected #k12-import-teas-pack-input in #k12-readiness-summary-strip");

  let exportTeasPackClick = null;
  let importTeasPackClick = null;
  let teasPackCallback = null;
  const teasPackInputEl = { value: "" };
  const exportTeasPackBtnEl = {
    id: "k12-export-teas-pack-btn",
    classList: { contains: () => false },
    getAttribute: (a) => (a === "id" ? "k12-export-teas-pack-btn" : null),
    addEventListener: (ev, fn) => { if (ev === "click") exportTeasPackClick = fn; }
  };
  const importTeasPackBtnEl = {
    id: "k12-import-teas-pack-btn",
    classList: { contains: () => false },
    getAttribute: (a) => (a === "id" ? "k12-import-teas-pack-btn" : null),
    addEventListener: (ev, fn) => { if (ev === "click") importTeasPackClick = fn; }
  };
  const teasPackMockRoot = {
    getAttribute: () => "teacher-ravi",
    querySelector: (sel) => {
      if (sel === "#k12-export-teas-pack-btn") return exportTeasPackBtnEl;
      if (sel === "#k12-import-teas-pack-btn") return importTeasPackBtnEl;
      if (sel === "#k12-import-teas-pack-input") return teasPackInputEl;
      return null;
    },
    querySelectorAll: () => []
  };
  const teasPackWired = wireHitlReviewQueueHandlers(
    teasPackMockRoot,
    base,
    fetch,
    (res) => { teasPackCallback = res; },
    teasSyncState
  );
  assert.equal(teasPackWired, true);
  assert.equal(typeof exportTeasPackClick, "function", "#k12-export-teas-pack-btn handler must be wired");
  assert.equal(typeof importTeasPackClick, "function", "#k12-import-teas-pack-btn handler must be wired");

  await exportTeasPackClick();
  assert.equal(teasPackCallback?.action, "export-teas-pack");
  assert.equal(teasPackCallback?.ok, true);
  assert.equal(teasPackCallback?.verification?.valid, true);
  assert.ok(teasPackCallback?.pack && Array.isArray(teasPackCallback.pack.events), "Expected exported signed TEAS pack");

  const exportedTeasSha = teasPackCallback.pack.pack_sha256;
  teasPackInputEl.value = JSON.stringify(teasPackCallback.pack);
  await importTeasPackClick();
  assert.equal(teasPackCallback?.action, "import-teas-pack");
  assert.equal(teasPackCallback?.ok, true);
  assert.ok(teasPackCallback?.imported >= 1, "Expected imported >= 1 for signed TEAS pack import");
  assert.equal(teasPackCallback?.verified_sha256, exportedTeasSha);

  // 11. Full TEAS pack roundtrip: POST teas-telemetry -> GET export-pack -> POST import-pack (valid & tampered pack_sha256) -> GET stats
  const roundtripPostRes = await fetch(`${base}/api/k12-curriculum/NCERT-G11-PHY-KINEMATICS/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      studentId: "student-rohan",
      scorePct: 100,
      perseusCorrect: 4,
      perseusTotal: 4,
      hintsUsed: 0,
      elapsedSec: 20
    })
  });
  assert.equal(roundtripPostRes.status, 200);
  const roundtripPostJson = await roundtripPostRes.json();
  assert.equal(roundtripPostJson.status, "ok");
  assert.equal(roundtripPostJson.chapterId, "NCERT-G11-PHY-KINEMATICS");

  const roundtripExportRes = await fetch(`${base}/api/k12-curriculum/teas-telemetry/export-pack`);
  assert.equal(roundtripExportRes.status, 200);
  const roundtripPack = await roundtripExportRes.json();
  assert.equal(roundtripPack.schema_version, "aasha.k12.teas.pack.v1");
  assert.equal(roundtripPack.total_events, 6);
  assert.equal(roundtripPack.events.length, 6);
  assert.ok(roundtripPack.events.some((e) => e.eventId === roundtripPostJson.eventId && e.studentId === "student-rohan"));
  assert.match(roundtripPack.pack_sha256, /^[a-f0-9]{64}$/);

  const tamperedShaPack = {
    ...roundtripPack,
    pack_sha256: "0".repeat(64)
  };
  const tamperedShaRes = await fetch(`${base}/api/k12-curriculum/teas-telemetry/import-pack`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(tamperedShaPack)
  });
  assert.equal(tamperedShaRes.status, 400);
  const tamperedShaJson = await tamperedShaRes.json();
  assert.equal(tamperedShaJson.error, "INVALID_TEAS_PACK_SHA256");

  const roundtripImportRes = await fetch(`${base}/api/k12-curriculum/teas-telemetry/import-pack`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(roundtripPack)
  });
  assert.equal(roundtripImportRes.status, 200);
  const roundtripImportJson = await roundtripImportRes.json();
  assert.equal(roundtripImportJson.status, "ok");
  assert.equal(roundtripImportJson.imported, 6);
  assert.equal(roundtripImportJson.verified_sha256, roundtripPack.pack_sha256);

  const roundtripStatsRes = await fetch(`${base}/api/k12-curriculum/stats`);
  assert.equal(roundtripStatsRes.status, 200);
  const roundtripStats = await roundtripStatsRes.json();
  assert.deepEqual(roundtripStats.teas_telemetry, {
    total_events: 6,
    unique_students: 5,
    avg_score_pct: 83.33,
    perseus_accuracy_pct: 75
  });

  // 12. Low-mastery TEAS telemetry detection & remediation worksheet join
  const lowMasteryPostRes = await fetch(`${base}/api/k12-curriculum/NCERT-G06-MATH-FRACTIONS/teas-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      studentId: "student-meera",
      scorePct: 40,
      perseusCorrect: 1,
      perseusTotal: 4,
      hintsUsed: 3,
      elapsedSec: 95
    })
  });
  assert.equal(lowMasteryPostRes.status, 200);

  const lowMasteryRes = await fetch(`${base}/api/k12-curriculum/teas-telemetry/low-mastery?threshold=70`);
  assert.equal(lowMasteryRes.status, 200);
  const lowMasteryJson = await lowMasteryRes.json();
  assert.equal(lowMasteryJson.schema_version, "aasha.k12.teas_low_mastery.v1");
  assert.equal(lowMasteryJson.threshold, 70);
  assert.ok(lowMasteryJson.total_flagged >= 1, `Expected total_flagged >= 1, got ${lowMasteryJson.total_flagged}`);
  assert.ok(Array.isArray(lowMasteryJson.chapters) && lowMasteryJson.chapters.length === lowMasteryJson.total_flagged);
  const flaggedFractions = lowMasteryJson.chapters.find((c) => c.chapter_id === "NCERT-G06-MATH-FRACTIONS");
  assert.ok(flaggedFractions, "Expected NCERT-G06-MATH-FRACTIONS in low-mastery chapters");
  assert.equal(flaggedFractions.needs_remediation, true);
  assert.equal(flaggedFractions.avg_score_pct, 70);
  assert.equal(flaggedFractions.perseus_accuracy_pct, 62.5);
  assert.equal(flaggedFractions.worksheet_id, "REM-WS-G06-FRACTIONS-01");
  assert.equal(flaggedFractions.subject, "math");
  assert.equal(flaggedFractions.grade, 6);

  // Verify fetchLowMasteryChapters (online + offline fallback) and renderK12ReadinessSummaryStrip
  const fetchedLowMastery = await fetchLowMasteryChapters(base, 70);
  assert.equal(fetchedLowMastery.ok, true);
  assert.equal(fetchedLowMastery.total_flagged, lowMasteryJson.total_flagged);
  assert.ok(fetchedLowMastery.chapters.some((c) => c.chapter_id === "NCERT-G06-MATH-FRACTIONS"));

  const offlineLowMastery = await fetchLowMasteryChapters(base, 70, async () => {
    throw new Error("OFFLINE");
  });
  assert.deepEqual(offlineLowMastery, { ok: false, total_flagged: 0, chapters: [] });

  const stripWithLowMasteryHtml = renderK12ReadinessSummaryStrip(roundtripStats, null, lowMasteryJson);
  assert.ok(!stripWithLowMasteryHtml.includes("http://") && !stripWithLowMasteryHtml.includes("https://"), "Readiness strip must have zero external URLs");
  assert.ok(stripWithLowMasteryHtml.includes('id="k12-low-mastery-badge"'), "Expected #k12-low-mastery-badge");
  assert.ok(
    stripWithLowMasteryHtml.includes(`data-low-mastery-count="${lowMasteryJson.total_flagged}"`),
    `Expected data-low-mastery-count="${lowMasteryJson.total_flagged}"`
  );
  assert.ok(stripWithLowMasteryHtml.includes('id="k12-low-mastery-links"'), "Expected #k12-low-mastery-links");
  assert.ok(stripWithLowMasteryHtml.includes('class="k12-remediation-link"'), "Expected .k12-remediation-link");
  assert.ok(stripWithLowMasteryHtml.includes('data-chapter-id="NCERT-G06-MATH-FRACTIONS"'), "Expected data-chapter-id on remediation link");
  assert.ok(stripWithLowMasteryHtml.includes('data-worksheet-id="REM-WS-G06-FRACTIONS-01"'), "Expected data-worksheet-id on remediation link");
  assert.ok(stripWithLowMasteryHtml.includes('href="#k12-chapter-NCERT-G06-MATH-FRACTIONS"'), "Expected href=#k12-chapter-NCERT-G06-MATH-FRACTIONS");

  const singleFlaggedStripHtml = renderK12ReadinessSummaryStrip(roundtripStats, null, {
    ...lowMasteryJson,
    total_flagged: 1,
    chapters: [flaggedFractions]
  });
  assert.ok(singleFlaggedStripHtml.includes('id="k12-low-mastery-badge"'));
  assert.ok(singleFlaggedStripHtml.includes('data-low-mastery-count="1"'), 'Expected data-low-mastery-count="1"');
  assert.ok(singleFlaggedStripHtml.includes('class="k12-remediation-link"'));
  assert.ok(singleFlaggedStripHtml.includes('data-worksheet-id="REM-WS-G06-FRACTIONS-01"'));

  const stripDefaultHtml = renderK12ReadinessSummaryStrip(roundtripStats);
  assert.ok(stripDefaultHtml.includes('data-low-mastery-count="0"'), "Expected backward-compatible data-low-mastery-count=0 when lowMasteryData omitted");

  const lowMasteryBadgeEl = {
    attrs: {},
    textContent: "",
    setAttribute(k, v) { this.attrs[k] = String(v); }
  };
  const lowMasteryLinksEl = { innerHTML: "" };
  const mockStripRoot = {
    querySelector: (sel) => {
      if (sel === "#k12-low-mastery-badge") return lowMasteryBadgeEl;
      if (sel === "#k12-low-mastery-links") return lowMasteryLinksEl;
      return null;
    }
  };
  const refreshedStrip = await refreshK12ReadinessStrip(mockStripRoot, base, fetch);
  assert.equal(refreshedStrip.ok, true);
  assert.equal(lowMasteryBadgeEl.attrs["data-low-mastery-count"], String(lowMasteryJson.total_flagged));
  assert.ok(lowMasteryBadgeEl.textContent.includes(`Needs Remediation: ${lowMasteryJson.total_flagged}`));
  assert.ok(lowMasteryLinksEl.innerHTML.includes('data-worksheet-id="REM-WS-G06-FRACTIONS-01"'));

  const statsIntoPwa = await loadK12StatsIntoPwa(fetch, base, 70);
  assert.equal(statsIntoPwa.ok, true);
  assert.equal(statsIntoPwa.lowMastery.total_flagged, lowMasteryJson.total_flagged);
  assert.ok(statsIntoPwa.html.includes(`data-low-mastery-count="${lowMasteryJson.total_flagged}"`));

  // 13. Bilingual Remediation Worksheets API, fetchRemediationWorksheet, renderK12RemediationDrawer & click wiring
  const wsListRes = await fetch(`${base}/api/k12-curriculum/remediation-worksheets`);
  assert.equal(wsListRes.status, 200);
  const wsListJson = await wsListRes.json();
  assert.equal(wsListJson.total_worksheets, 12);
  assert.ok(Array.isArray(wsListJson.worksheets) && wsListJson.worksheets.length === 12);

  const teacherWsRes = await fetch(`${base}/api/teacher/remediation-worksheet/NCERT-G01-MATH-COUNT`);
  assert.equal(teacherWsRes.status, 200);
  const teacherWsJson = await teacherWsRes.json();
  assert.ok(teacherWsJson.worksheet, "Expected worksheet in /api/teacher/remediation-worksheet/NCERT-G01-MATH-COUNT");
  assert.equal(teacherWsJson.worksheet.worksheet_id, "REM-WS-G01-COUNT-04");

  const fetchedWs = await fetchRemediationWorksheet("NCERT-G01-MATH-COUNT", base, fetch);
  assert.equal(fetchedWs.ok, true);
  assert.equal(fetchedWs.chapterId, "NCERT-G01-MATH-COUNT");
  assert.equal(fetchedWs.worksheet?.worksheet_id, "REM-WS-G01-COUNT-04");

  const offlineWs = await fetchRemediationWorksheet("NCERT-G01-MATH-COUNT", base, async () => {
    throw new Error("OFFLINE");
  });
  assert.deepEqual(offlineWs, {
    ok: false,
    chapterId: "NCERT-G01-MATH-COUNT",
    worksheet: null,
    bilingualRemediationSteps: []
  });

  const drawerHtml = renderK12RemediationDrawer(fetchedWs, "NCERT-G01-MATH-COUNT");
  assert.ok(!drawerHtml.includes("http://") && !drawerHtml.includes("https://"), "Remediation drawer must have zero external URLs");
  assert.ok(drawerHtml.includes('id="k12-remediation-drawer"'), "Expected #k12-remediation-drawer");
  assert.ok(drawerHtml.includes('id="k12-remediation-drawer-close"'), "Expected #k12-remediation-drawer-close");
  assert.ok(drawerHtml.includes("REM-WS-G01-COUNT-04"), "Expected REM-WS-G01-COUNT-04 in drawer HTML");
  assert.ok(
    drawerHtml.includes(fetchedWs.worksheet.misconception_addressed),
    "Expected misconception_addressed in drawer HTML"
  );
  assert.ok(
    drawerHtml.includes(fetchedWs.worksheet.bilingual_explanation_en),
    "Expected bilingual_explanation_en in drawer HTML"
  );
  assert.ok(
    drawerHtml.includes(fetchedWs.worksheet.bilingual_explanation_hi),
    "Expected bilingual_explanation_hi in drawer HTML"
  );
  assert.ok(
    Array.isArray(fetchedWs.worksheet.guided_practice_items) && fetchedWs.worksheet.guided_practice_items.length > 0,
    "Expected non-empty guided_practice_items"
  );
  for (const item of fetchedWs.worksheet.guided_practice_items) {
    assert.ok(drawerHtml.includes(item.prompt_en), "Expected guided_practice_items prompt_en in drawer HTML");
    assert.ok(drawerHtml.includes(item.prompt_hi), "Expected guided_practice_items prompt_hi in drawer HTML");
    assert.ok(drawerHtml.includes(item.answer), "Expected guided_practice_items answer in drawer HTML");
  }

  // Verify #k12-remediation-drawer-host in readiness strip and click wiring for .k12-remediation-link & #k12-remediation-drawer-close
  assert.ok(stripWithLowMasteryHtml.includes('id="k12-remediation-drawer-host"'), "Expected #k12-remediation-drawer-host in readiness strip");
  let linkClickHandler = null;
  let closeClickHandler = null;
  const mockCloseBtn = {
    addEventListener: (evt, fn) => {
      if (evt === "click") closeClickHandler = fn;
    }
  };
  const mockDrawerHost = {
    innerHTML: "",
    querySelector: (sel) => (sel === "#k12-remediation-drawer-close" ? mockCloseBtn : null)
  };
  const mockRemediationLink = {
    getAttribute: (attr) => (attr === "data-chapter-id" ? "NCERT-G01-MATH-COUNT" : null),
    addEventListener: (evt, fn) => {
      if (evt === "click") linkClickHandler = fn;
    }
  };
  const remediationMockRoot = {
    querySelector: (sel) => {
      if (sel === "#k12-remediation-drawer-host") return mockDrawerHost;
      if (sel === "#k12-remediation-drawer-close") return mockCloseBtn;
      return null;
    },
    querySelectorAll: (sel) => (sel === ".k12-remediation-link" ? [mockRemediationLink] : [])
  };
  let drawerCallback = null;
  const remediationWired = wireK12ReadinessRemediationHandlers(remediationMockRoot, base, fetch, (res) => {
    drawerCallback = res;
  });
  assert.equal(remediationWired, true);
  assert.equal(typeof linkClickHandler, "function", ".k12-remediation-link click handler must be wired");
  await linkClickHandler({ preventDefault: () => {} });
  assert.ok(mockDrawerHost.innerHTML.includes('id="k12-remediation-drawer"'), "Expected #k12-remediation-drawer rendered in host");
  assert.ok(mockDrawerHost.innerHTML.includes("REM-WS-G01-COUNT-04"), "Expected REM-WS-G01-COUNT-04 rendered in host");
  assert.equal(drawerCallback?.action, "open-remediation-drawer");
  assert.equal(typeof closeClickHandler, "function", "#k12-remediation-drawer-close click handler must be wired");
  closeClickHandler();
  assert.equal(mockDrawerHost.innerHTML, "", "Expected #k12-remediation-drawer-close to clear host");

  // 14. Remediation Guided Practice Evaluation, Live Completion Submission & Offline Outbox Replay
  const practiceItems14 = fetchedWs.worksheet.guided_practice_items;
  assert.ok(drawerHtml.includes('class="k12-remediation-answer-input"'), "Expected .k12-remediation-answer-input in drawer HTML");
  assert.ok(drawerHtml.includes('id="k12-remediation-submit-btn"'), "Expected #k12-remediation-submit-btn in drawer HTML");
  assert.ok(drawerHtml.includes('id="k12-remediation-feedback"'), "Expected #k12-remediation-feedback in drawer HTML");

  const evalPass = evaluateRemediationPractice(
    practiceItems14,
    practiceItems14.map((item) => `  ${String(item.answer || "").toUpperCase()}  `)
  );
  assert.equal(evalPass.totalCount, practiceItems14.length);
  assert.equal(evalPass.correctCount, practiceItems14.length);
  assert.equal(evalPass.postScorePct, 100);
  assert.equal(evalPass.masteryCleared, true);

  const evalFail = evaluateRemediationPractice(
    practiceItems14,
    practiceItems14.map(() => "__wrong_answer__")
  );
  assert.equal(evalFail.correctCount, 0);
  assert.equal(evalFail.postScorePct, 0);
  assert.equal(evalFail.masteryCleared, false);

  const runSuffix14 = `${process.pid}-${Date.now()}`;
  const liveSubmit = await submitRemediationCompletion(
    {
      studentId: `student-pwa-${runSuffix14}`,
      exportId: fetchedWs.worksheet.worksheet_id,
      nodeId: fetchedWs.worksheet.target_concept_node || "COUNTING-01",
      postScorePct: evalPass.postScorePct,
      attempts: 1,
    },
    base,
    fetch,
    null
  );
  assert.equal(liveSubmit.ok, true);
  assert.equal(liveSubmit.status, "ok");
  assert.equal(liveSubmit.masteryCleared, true);
  assert.equal(liveSubmit.xpEarned, 35);
  assert.match(liveSubmit.completion_sha256, /^[a-f0-9]{64}$/);

  // Wire #k12-remediation-submit-btn click handling inside wireK12ReadinessRemediationHandlers
  let submitClickHandler14 = null;
  let submitCallback14 = null;
  const feedbackEl14 = { textContent: "" };
  const inputEls14 = practiceItems14.map((item, idx) => ({
    value: ` ${item.answer} `,
    getAttribute: (attr) => (attr === "data-item-index" ? String(idx) : attr === "data-expected-answer" ? String(item.answer) : null),
  }));
  const submitBtnEl14 = {
    getAttribute: (attr) => {
      if (attr === "data-chapter-id") return "NCERT-G01-MATH-COUNT";
      if (attr === "data-worksheet-id") return fetchedWs.worksheet.worksheet_id;
      if (attr === "data-node-id") return `${fetchedWs.worksheet.target_concept_node || "COUNTING"}-BTN`;
      return null;
    },
    addEventListener: (evt, fn) => {
      if (evt === "click") submitClickHandler14 = fn;
    },
  };
  const submitHostEl14 = {
    innerHTML: "",
    querySelector: (sel) => {
      if (sel === "#k12-remediation-submit-btn") return submitBtnEl14;
      if (sel === "#k12-remediation-feedback") return feedbackEl14;
      return null;
    },
    querySelectorAll: (sel) => (sel === ".k12-remediation-answer-input" ? inputEls14 : []),
  };
  const submitRootEl14 = {
    getAttribute: (attr) => (attr === "data-student-id" ? `student-btn-${runSuffix14}` : null),
    querySelector: (sel) => {
      if (sel === "#k12-remediation-drawer-host") return submitHostEl14;
      if (sel === "#k12-remediation-submit-btn") return submitBtnEl14;
      if (sel === "#k12-remediation-feedback") return feedbackEl14;
      return null;
    },
    querySelectorAll: (sel) => (sel === ".k12-remediation-answer-input" ? inputEls14 : []),
  };
  wireK12ReadinessRemediationHandlers(submitRootEl14, base, fetch, (res) => {
    submitCallback14 = res;
  });
  assert.equal(typeof submitClickHandler14, "function", "#k12-remediation-submit-btn click handler must be wired");
  await submitClickHandler14();
  assert.equal(submitCallback14?.action, "submit-remediation-completion");
  assert.equal(submitCallback14?.ok, true);
  assert.equal(submitCallback14?.masteryCleared, true);
  assert.equal(submitCallback14?.xpEarned, 35);
  assert.ok(feedbackEl14.textContent.includes("100%"), "Expected score percentage in #k12-remediation-feedback");
  assert.ok(feedbackEl14.textContent.includes("Mastery Cleared"), "Expected Mastery Cleared in #k12-remediation-feedback");

  // Offline outbox queuing + syncRemediationCompletionsWithServer replay
  const offlineRemediationState = { remediationOutbox: [], syncedRemediations: [] };
  const offlineSubmit = await submitRemediationCompletion(
    {
      studentId: `student-offline-${runSuffix14}`,
      exportId: fetchedWs.worksheet.worksheet_id,
      nodeId: `${fetchedWs.worksheet.target_concept_node || "COUNTING"}-OFFLINE`,
      postScorePct: 100,
      attempts: 1,
    },
    base,
    async () => {
      throw new Error("OFFLINE_SIMULATED");
    },
    offlineRemediationState
  );
  assert.equal(offlineSubmit.ok, false);
  assert.equal(offlineSubmit.queuedOffline, true);
  assert.equal(offlineRemediationState.remediationOutbox.length, 1);

  const replayResult = await syncRemediationCompletionsWithServer(offlineRemediationState, base, fetch);
  assert.equal(replayResult.ok, true);
  assert.equal(replayResult.syncedCount, 1);
  assert.equal(replayResult.remainingCount, 0);
  assert.equal(offlineRemediationState.remediationOutbox.length, 0);
  assert.equal(offlineRemediationState.syncedRemediations.length, 1);
  assert.equal(offlineRemediationState.syncedRemediations[0].masteryCleared, true);
  assert.equal(offlineRemediationState.syncedRemediations[0].xpEarned, 35);
  assert.match(offlineRemediationState.syncedRemediations[0].completion_sha256, /^[a-f0-9]{64}$/);

  // 15. PWA Student Seva Certificate preview & client helper
  const sevaStudentId15 = `stu_seva_${runSuffix14}`;
  const sevaLive15 = await fetchStudentSevaCertificate(sevaStudentId15, base, fetch);
  assert.equal(sevaLive15.ok, true);
  assert.equal(sevaLive15.certificate?.status, "ok");
  assert.equal(sevaLive15.certificate?.student_id, sevaStudentId15);
  assert.ok(String(sevaLive15.certificate?.seva_mission || "").length > 0);
  assert.equal(typeof sevaLive15.certificate?.chapters_passed, "number");
  assert.equal(typeof sevaLive15.certificate?.coins_balance, "number");
  assert.match(String(sevaLive15.certificate?.certificate_sha256 || ""), /^[a-f0-9]{64}$/);
  assert.ok(String(sevaLive15.certificate?.parent_sms_hi || "").includes(sevaStudentId15));
  assert.ok(String(sevaLive15.certificate?.parent_sms_en || "").includes(sevaStudentId15));

  const sevaNoFetch15 = await fetchStudentSevaCertificate(sevaStudentId15, base, null);
  assert.equal(sevaNoFetch15.ok, false);
  assert.equal(sevaNoFetch15.offline, true);
  assert.equal(sevaNoFetch15.error, "OFFLINE_NO_FETCH");

  const sevaOfflineErr15 = await fetchStudentSevaCertificate(sevaStudentId15, base, async () => {
    throw new Error("OFFLINE_SIMULATED");
  });
  assert.equal(sevaOfflineErr15.ok, false);
  assert.equal(sevaOfflineErr15.offline, true);
  assert.equal(sevaOfflineErr15.error, "OFFLINE_SIMULATED");

  const sevaEmptyHtml15 = renderStudentSevaCertificatePreviewCard(null, sevaStudentId15);
  assert.ok(sevaEmptyHtml15.includes('id="student-seva-certificate-preview-card"'));
  assert.ok(sevaEmptyHtml15.includes('id="btn-fetch-seva-certificate"'));
  assert.ok(sevaEmptyHtml15.includes("Refresh Seva Certificate"));
  assert.ok(sevaEmptyHtml15.includes('id="student-seva-certificate-body"'));

  const sevaPreviewHtml15 = renderStudentSevaCertificatePreviewCard(
    {
      ...sevaLive15.certificate,
      seva_mission: `${sevaLive15.certificate.seva_mission} <script>alert(1)</script>`,
    },
    sevaStudentId15
  );
  assert.ok(!sevaPreviewHtml15.includes("<script>alert(1)</script>"), "seva_mission must be HTML-escaped");
  assert.ok(sevaPreviewHtml15.includes("&lt;script&gt;alert(1)&lt;/script&gt;"));
  assert.ok(sevaPreviewHtml15.includes(sevaLive15.certificate.certificate_sha256));
  assert.ok(sevaPreviewHtml15.includes(String(sevaLive15.certificate.chapters_passed)));
  assert.ok(sevaPreviewHtml15.includes(String(sevaLive15.certificate.coins_balance)));
  assert.ok(sevaPreviewHtml15.includes(sevaLive15.certificate.parent_sms_hi));
  assert.ok(sevaPreviewHtml15.includes(sevaLive15.certificate.parent_sms_en));

  let sevaClickHandler15 = null;
  const sevaBodyEl15 = { innerHTML: "" };
  const sevaBtnEl15 = {
    addEventListener: (evt, fn) => {
      if (evt === "click") sevaClickHandler15 = fn;
    },
  };
  const sevaRootEl15 = {
    getAttribute: (attr) => (attr === "data-student-id" ? sevaStudentId15 : null),
    querySelector: (sel) => {
      if (sel === "#btn-fetch-seva-certificate") return sevaBtnEl15;
      if (sel === "#student-seva-certificate-body") return sevaBodyEl15;
      return null;
    },
  };
  const wiredSeva15 = wireStudentSevaCertificateHandlers(sevaRootEl15, base, fetch, sevaStudentId15);
  assert.equal(wiredSeva15, true);
  assert.equal(typeof sevaClickHandler15, "function", "#btn-fetch-seva-certificate click handler must be wired");
  await sevaClickHandler15();
  assert.ok(sevaBodyEl15.innerHTML.includes(sevaLive15.certificate.seva_mission));
  assert.ok(sevaBodyEl15.innerHTML.includes(sevaLive15.certificate.certificate_sha256));
  assert.ok(sevaBodyEl15.innerHTML.includes(sevaLive15.certificate.parent_sms_hi));
  assert.ok(sevaBodyEl15.innerHTML.includes(sevaLive15.certificate.parent_sms_en));

  // 16. Main PWA dashboard mounts renderStudentSevaCertificatePreviewCard
  const dashboardHtml16 = renderTeacherCohortDashboard({ studentId: sevaStudentId15 });
  assert.ok(
    dashboardHtml16.includes('id="student-seva-certificate-preview-card"'),
    'Expected id="student-seva-certificate-preview-card" in renderTeacherCohortDashboard output'
  );
  assert.ok(
    dashboardHtml16.includes('id="btn-fetch-seva-certificate"'),
    'Expected id="btn-fetch-seva-certificate" in renderTeacherCohortDashboard output'
  );

  // 17. wireTeacherCohortDashboardHandlers wires #student-seva-certificate-preview-card idempotently
  const nullRootRes17 = wireTeacherCohortDashboardHandlers(null, base, fetch, { studentId: "stu_local_01" });
  assert.deepEqual(nullRootRes17, { ok: false, wiredSevaCertificate: false });

  const dashboardHtml17 = renderTeacherCohortDashboard({
    studentId: "stu_local_01",
    centerName: "Noida Pilot Centre",
    totalLearners: 12,
  });
  assert.ok(
    dashboardHtml17.includes('id="student-seva-certificate-preview-card"'),
    'Expected id="student-seva-certificate-preview-card" in renderTeacherCohortDashboard output'
  );
  assert.ok(
    dashboardHtml17.includes('id="btn-fetch-seva-certificate"'),
    'Expected id="btn-fetch-seva-certificate" in renderTeacherCohortDashboard output'
  );

  const sevaClickListeners17 = [];
  const sevaBodyEl17 = { innerHTML: "" };
  const sevaBtnEl17 = {
    dataset: {},
    addEventListener: (evt, fn) => {
      if (evt === "click") sevaClickListeners17.push(fn);
    },
  };
  const sevaCardEl17 = {
    getAttribute: (attr) => (attr === "data-student-id" ? "stu_local_01" : null),
    querySelector: (sel) => {
      if (sel === "#btn-fetch-seva-certificate") return sevaBtnEl17;
      if (sel === "#student-seva-certificate-body") return sevaBodyEl17;
      return null;
    },
  };
  const dashboardRootEl17 = {
    id: "teacher-cohort-dashboard",
    querySelector: (sel) => {
      if (sel === "#student-seva-certificate-preview-card") return sevaCardEl17;
      return null;
    },
  };

  const wiredDash17 = wireTeacherCohortDashboardHandlers(
    dashboardRootEl17,
    base,
    fetch,
    { studentId: "stu_local_01" }
  );
  assert.deepEqual(wiredDash17, {
    ok: true,
    wiredSevaCertificate: true,
    studentId: "stu_local_01",
  });
  assert.equal(sevaClickListeners17.length, 1, "Expected 1 click listener attached");

  // Idempotency check: second call must not attach a duplicate listener
  const wiredDash17Repeat = wireTeacherCohortDashboardHandlers(
    dashboardRootEl17,
    base,
    fetch,
    { studentId: "stu_local_01" }
  );
  assert.deepEqual(wiredDash17Repeat, {
    ok: true,
    wiredSevaCertificate: true,
    studentId: "stu_local_01",
  });
  assert.equal(sevaClickListeners17.length, 1, "Expected idempotent wiring (still 1 listener)");

  const expectedSeva17 = await fetchStudentSevaCertificate("stu_local_01", base, fetch);
  assert.equal(expectedSeva17.ok, true);
  await sevaClickListeners17[0]();
  assert.ok(
    sevaBodyEl17.innerHTML.includes(expectedSeva17.certificate.certificate_sha256),
    "Expected live certificate_sha256 in #student-seva-certificate-body.innerHTML"
  );
  assert.ok(
    sevaBodyEl17.innerHTML.includes(expectedSeva17.certificate.parent_sms_en),
    "Expected live parent_sms_en in #student-seva-certificate-body.innerHTML"
  );
  assert.ok(
    sevaBodyEl17.innerHTML.includes(expectedSeva17.certificate.parent_sms_hi),
    "Expected live parent_sms_hi in #student-seva-certificate-body.innerHTML"
  );

  // 18. renderActiveTab("facilitator") + wireActiveTabHandlers end-to-end wiring
  const tabState18 = {
    cohortSummary: {
      studentId: "stu_local_01",
      centerName: "Noida Pilot Centre",
      totalLearners: 12,
    },
  };
  const facilitatorHtml18 = renderActiveTab(tabState18, "facilitator");
  assert.ok(
    facilitatorHtml18.includes('id="teacher-cohort-dashboard"'),
    'Expected id="teacher-cohort-dashboard" in renderActiveTab(state, "facilitator")'
  );
  assert.ok(
    facilitatorHtml18.includes('id="student-seva-certificate-preview-card"'),
    'Expected id="student-seva-certificate-preview-card" in renderActiveTab(state, "facilitator")'
  );

  const sevaClickListeners18 = [];
  const sevaBodyEl18 = { innerHTML: "" };
  const sevaBtnEl18 = {
    dataset: {},
    addEventListener: (evt, fn) => {
      if (evt === "click") sevaClickListeners18.push(fn);
    },
  };
  const sevaCardEl18 = {
    getAttribute: (attr) => (attr === "data-student-id" ? "stu_local_01" : null),
    querySelector: (sel) => {
      if (sel === "#btn-fetch-seva-certificate") return sevaBtnEl18;
      if (sel === "#student-seva-certificate-body") return sevaBodyEl18;
      return null;
    },
  };
  const mockRoot18 = {
    id: "teacher-cohort-dashboard",
    querySelector: (sel) => {
      if (sel === "#student-seva-certificate-preview-card") return sevaCardEl18;
      return null;
    },
  };

  const wiredFac18 = wireActiveTabHandlers(
    mockRoot18,
    "facilitator",
    tabState18,
    base,
    fetch
  );
  assert.deepEqual(wiredFac18, {
    ok: true,
    tab: "facilitator",
    wiredSevaCertificate: true,
    studentId: "stu_local_01",
  });
  assert.equal(sevaClickListeners18.length, 1, "Expected 1 click listener on #btn-fetch-seva-certificate");

  const expectedSeva18 = await fetchStudentSevaCertificate("stu_local_01", base, fetch);
  assert.equal(expectedSeva18.ok, true);
  await sevaClickListeners18[0]();
  assert.ok(
    sevaBodyEl18.innerHTML.includes(expectedSeva18.certificate.certificate_sha256),
    "Expected live certificate_sha256 in #student-seva-certificate-body.innerHTML"
  );
  assert.ok(
    sevaBodyEl18.innerHTML.includes(expectedSeva18.certificate.parent_sms_en),
    "Expected live parent_sms_en in #student-seva-certificate-body.innerHTML"
  );
  assert.ok(
    sevaBodyEl18.innerHTML.includes(expectedSeva18.certificate.parent_sms_hi),
    "Expected live parent_sms_hi in #student-seva-certificate-body.innerHTML"
  );

  const wiredHome18 = wireActiveTabHandlers(mockRoot18, "home", {}, base, fetch);
  assert.deepEqual(wiredHome18, {
    ok: true,
    tab: "home",
    wiredSevaCertificate: false,
  });

  const wiredNull18 = wireActiveTabHandlers(null, "facilitator", {}, base, fetch);
  assert.deepEqual(wiredNull18, {
    ok: false,
    tab: "facilitator",
    wiredSevaCertificate: false,
  });

  // 19. G46_PWA_OFFLINE_SEVA_CACHE_AND_TAB_STUDIO: SW precache + Seva offline cache + Learn/Practice Studio wiring
  const { PRECACHE_ASSETS: swPrecache19 } = await import("../Aasha-AI/aasha-student-pwa/sw.js");
  assert.ok(
    Array.isArray(swPrecache19) && swPrecache19.includes("/api/student/stu_local_01/seva-certificate"),
    "Expected PRECACHE_ASSETS in sw.js to include /api/student/stu_local_01/seva-certificate"
  );
  assert.ok(
    swPrecache19.length >= 40,
    `Expected PRECACHE_ASSETS to have >= 40 routes, got ${swPrecache19.length}`
  );

  const prevLocalStorage19 = globalThis.localStorage;
  const mockStore19 = new Map();
  globalThis.localStorage = {
    getItem: (k) => (mockStore19.has(k) ? mockStore19.get(k) : null),
    setItem: (k, v) => {
      mockStore19.set(k, String(v));
    },
    removeItem: (k) => mockStore19.delete(k),
  };
  try {
    const liveSeva19 = await fetchStudentSevaCertificate("stu_local_01", base, fetch);
    assert.equal(liveSeva19.ok, true);
    assert.ok(
      mockStore19.has("aasha_seva_cert_stu_local_01"),
      "Expected fetchStudentSevaCertificate to cache response under aasha_seva_cert_stu_local_01"
    );

    const offlineFetch19 = async () => {
      throw new Error("Network offline");
    };
    const offlineSeva19 = await fetchStudentSevaCertificate("stu_local_01", base, offlineFetch19);
    assert.deepEqual(offlineSeva19, {
      ok: true,
      cachedOffline: true,
      certificate: liveSeva19.certificate,
    });
  } finally {
    if (prevLocalStorage19 === undefined) {
      delete globalThis.localStorage;
    } else {
      globalThis.localStorage = prevLocalStorage19;
    }
  }

  const studioCompileBtn19 = {
    dataset: {},
    addEventListener: () => {},
  };
  const studioPanelEl19 = { id: "studio-book-compiler-panel" };
  const mockLearnRoot19 = {
    querySelector: (sel) => {
      if (sel === "#studio-book-compiler-panel") return studioPanelEl19;
      if (sel === "#studio-book-compile-btn") return studioCompileBtn19;
      return null;
    },
  };
  const wiredLearnStudio19 = wireActiveTabHandlers(mockLearnRoot19, "learn", {}, base, fetch);
  assert.deepEqual(wiredLearnStudio19, {
    ok: true,
    tab: "learn",
    wiredSevaCertificate: false,
    wiredStudioCompiler: true,
  });

  // 20. G46_SEVA_ID_LOOKUP_AND_40TH_ROUTE_AUDIT: #seva-student-id-input rendering, live lookup & 40th SW route audit
  const sevaCardHtml20 = renderStudentSevaCertificatePreviewCard(null, "stu_local_01");
  assert.ok(
    sevaCardHtml20.includes('id="seva-student-id-input"'),
    'Expected id="seva-student-id-input" in renderStudentSevaCertificatePreviewCard(null, "stu_local_01")'
  );
  assert.ok(
    sevaCardHtml20.includes('value="stu_local_01"'),
    'Expected value="stu_local_01" on #seva-student-id-input'
  );

  let sevaClickHandler20 = null;
  const sevaInputEl20 = { value: "stu_pilot_02" };
  const sevaBodyEl20 = { innerHTML: "" };
  const sevaBtnEl20 = {
    dataset: {},
    addEventListener: (evt, fn) => {
      if (evt === "click") sevaClickHandler20 = fn;
    },
  };
  const sevaRootEl20 = {
    getAttribute: (attr) => (attr === "data-student-id" ? "stu_local_01" : null),
    querySelector: (sel) => {
      if (sel === "#seva-student-id-input") return sevaInputEl20;
      if (sel === "#btn-fetch-seva-certificate") return sevaBtnEl20;
      if (sel === "#student-seva-certificate-body") return sevaBodyEl20;
      return null;
    },
  };

  const fetchCalls20 = [];
  const wrappedFetch20 = async (url, opts) => {
    fetchCalls20.push(String(url));
    return fetch(url, opts);
  };

  const wiredSeva20 = wireStudentSevaCertificateHandlers(sevaRootEl20, base, wrappedFetch20, "stu_local_01");
  assert.equal(wiredSeva20, true);
  assert.equal(typeof sevaClickHandler20, "function", "#btn-fetch-seva-certificate click handler must be wired");

  const expectedPilot20 = await fetchStudentSevaCertificate("stu_pilot_02", base, fetch);
  assert.equal(expectedPilot20.ok, true);
  assert.equal(expectedPilot20.certificate?.student_id, "stu_pilot_02");

  await sevaClickHandler20();
  assert.ok(
    fetchCalls20.some((u) => u.endsWith("/api/student/stu_pilot_02/seva-certificate")),
    `Expected GET /api/student/stu_pilot_02/seva-certificate, got: ${JSON.stringify(fetchCalls20)}`
  );
  assert.ok(
    sevaBodyEl20.innerHTML.includes(expectedPilot20.certificate.certificate_sha256),
    "Expected stu_pilot_02 certificate_sha256 in #student-seva-certificate-body.innerHTML"
  );

  console.log("✅ K-12 Curriculum Index, Teacher HITL Review Queue, Offline Arena & TEAS Telemetry HTTP Test PASSED (20/20)");
} finally {
  await app.close();
}
