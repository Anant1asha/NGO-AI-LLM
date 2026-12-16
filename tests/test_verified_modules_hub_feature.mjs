import assert from "node:assert/strict";
import * as appMod from "../Aasha-AI/aasha-student-pwa/src/app.js";
import * as vmhMod from "../Aasha-AI/aasha-student-pwa/src/features/verified_modules_hub.js";

const expectedExports = [
  "fetchVerifiedModulesCatalog",
  "fetchThreePlaneLoopStatus",
  "fetchThreePlaneJobs",
  "fetchGurukulStats",
  "promoteHitlModule",
  "promoteAllValidHitlModules",
  "enqueueThreePlaneJob",
  "processColabQueue",
  "renderGurukulCurriculumCard",
  "renderVerifiedModulesCatalogCard",
  "renderThreePlaneLoopStatusCard",
  "attachVerifiedModulesHubHandlers",
];

for (const sym of expectedExports) {
  assert.ok(sym in vmhMod, `verified_modules_hub.js missing export: ${sym}`);
  assert.equal(appMod[sym], vmhMod[sym], `app.js re-export mismatch for ${sym}`);
}

const cardHtml = vmhMod.renderVerifiedModulesCatalogCard(
  {
    hitl_pending_count: 2,
    verified_modules: [
      {
        filename: "NCERT_C8_Friction_<script>alert(1)</script>.html",
        size_bytes: 20480,
        sha256: "abcdef1234567890",
        launch_url: "/verified-modules/NCERT_C8_Friction.html",
      },
    ],
  },
  "http://127.0.0.1:3000"
);
assert.ok(cardHtml.includes("Verified Offline Modules (1)"));
assert.ok(cardHtml.includes("min-height:44px"));
assert.ok(!cardHtml.includes("<script>alert(1)</script>"), "XSS payload must be escaped");

const statusHtml = vmhMod.renderThreePlaneLoopStatusCard({
  status: "ok",
  live_counts: {
    colab_queue: 1,
    kaggle_queue: 2,
    hitl_review_queue: 3,
    approved_releases: 4,
    verified_offline_modules: 5,
  },
});
assert.ok(statusHtml.includes("3-Plane Autonomous Loop Status (OK)"));
assert.ok(statusHtml.includes("Verified Dist:</strong> 5"));

const mockFetch = async (url) => ({
  ok: true,
  json: async () =>
    url.includes("/api/verified-modules")
      ? { status: "ok", verified_count: 1, hitl_pending_count: 0, verified_modules: [{ filename: "c8.html", size_bytes: 1024, sha256: "1234567890ab", launch_url: "/verified-modules/c8.html" }] }
      : { status: "ok", live_counts: { colab_queue: 0, kaggle_queue: 0, hitl_review_queue: 0, approved_releases: 1, verified_offline_modules: 1 } },
});

const cat = await vmhMod.fetchVerifiedModulesCatalog("http://127.0.0.1:3000", mockFetch);
assert.equal(cat.verified_count, 1);
const st = await vmhMod.fetchThreePlaneLoopStatus("http://127.0.0.1:3000", mockFetch);
assert.equal(st.live_counts.verified_offline_modules, 1);


const tabState = {
  apiBase: "http://127.0.0.1:3000",
  verifiedModulesCatalog: {
    hitl_pending_count: 1,
    verified_modules: [{ filename: "NCERT_C8_Friction.html", size_bytes: 16384, sha256: "deadbeef1234", launch_url: "/verified-modules/NCERT_C8_Friction.html" }],
  },
  threePlaneStatus: {
    status: "ok",
    live_counts: { colab_queue: 2, kaggle_queue: 1, hitl_review_queue: 1, approved_releases: 3, verified_offline_modules: 4 },
  },
  cohortSummary: {
    threePlaneStatus: {
      status: "ok",
      live_counts: { colab_queue: 2, kaggle_queue: 1, hitl_review_queue: 1, approved_releases: 3, verified_offline_modules: 4 },
    },
  },
};

const learnHtml = appMod.renderActiveTab(tabState, "learn");
assert.ok(learnHtml.includes("NCERT_C8_Friction.html"), "learn tab must include verified offline modules");
const facilitatorHtml = appMod.renderActiveTab(tabState, "facilitator");
assert.ok(facilitatorHtml.includes("3-Plane Autonomous Loop Status (OK)"), "facilitator tab must include 3-plane status");
const modulesTabHtml = appMod.renderActiveTab(tabState, "modules");
assert.ok(modulesTabHtml.includes('id="verified-modules-3plane-tab"'), "modules tab must render verified-modules-3plane-tab");

console.log("✅ Verified Modules Hub Feature & 3-Plane PWA Wiring Test PASSED (5/5 exports verified).");

import fs from "node:fs";
const idxHtml = fs.readFileSync(new URL("../Aasha-AI/aasha-student-pwa/index.html", import.meta.url), "utf-8");
assert.ok(idxHtml.includes("attachVerifiedModulesHubHandlers(mount"), "index.html must attach hub handlers");
assert.ok(idxHtml.includes("hydrateVerifiedModulesAnd3Plane"), "index.html must hydrate verified modules & 3-plane status");
assert.ok(idxHtml.includes("btn-toggle-modules"), "index.html must expose Modules / 3-Plane quick button");

assert.ok(cardHtml.includes("promote-all-hitl-modules"), "card must render Promote All Valid button when hitl_pending_count > 0");

assert.ok(statusHtml.includes("enqueue-3plane-job"), "3-plane status card must render Queue Job control");
assert.ok(statusHtml.includes("process-colab-queue"), "3-plane status card must render Run Queue control");

const gHtml = appMod.renderGurukulCurriculumCard({ status: "ok", total_items: 42, subjects: [{ subject: "Science", grade: "8", count: 42 }] });
assert.ok(gHtml.includes("gurukul-curriculum-card") && gHtml.includes("42 items"), "Gurukul curriculum card must render item count");

const jobsCardHtml = vmhMod.renderThreePlaneLoopStatusCard(
  { status: "ok", live_counts: { colab_queue: 1 } },
  { jobs: [{ topic: "Friction <script>xss</script>", target: "colab", status: "queued" }] }
);
assert.ok(jobsCardHtml.includes("three-plane-jobs-list"), "3-plane card must render recent jobs list");
assert.ok(!jobsCardHtml.includes("<script>xss</script>"), "Job topic XSS payload must be escaped");

// v6 .kpack catalog button + interactive bilingual player checks
const kpackCardHtml = vmhMod.renderVerifiedModulesCatalogCard(
  {
    hitl_pending_count: 0,
    verified_modules: [
      {
        filename: "NCERT_G08_SCI_CH11.kpack",
        artifact_type: "kpack",
        size_bytes: 12288,
        sha256: "cafe12345678",
        launch_url: "/verified-modules/NCERT_G08_SCI_CH11.kpack",
      },
    ],
  },
  "http://127.0.0.1:3000"
);
assert.ok(kpackCardHtml.includes('data-action="launch-kpack-module"'), ".kpack must render Open .kpack button");
assert.ok(kpackCardHtml.includes("v6 .kpack"), ".kpack must render v6 .kpack badge");
assert.ok(kpackCardHtml.includes('data-testid="kpack-player-container"'), "hub must include kpack-player-container");

const sampleKpack = {
  chapter_id: "NCERT-G08-SCI-CH11",
  title: "Force and Pressure",
  board: "NCERT",
  grade: 8,
  subject: "science",
  release_status: "APPROVED",
  tln_nodes: [
    {
      node_id: "NCERT-G08-SCI-CH11:TLN-1",
      title_en: "Pressure = Force / Area",
      title_hi: "दाब = बल / क्षेत्रफल",
      retry_analogy: { en: "Sharp knife cuts easier due to smaller area.", hi: "तेज चाकू कम क्षेत्रफल से आसानी से काटता है।" },
      tier_scripts_5min: {
        tier_1_foundational: { en: "Foundational EN", hi: "आधारभूत HI", hinglish: "Foundational Hinglish" },
        tier_2_standard: { en: "Standard EN", hi: "मानक HI", hinglish: "Standard Hinglish" },
        tier_3_advanced: { en: "Advanced EN", hi: "उन्नत HI", hinglish: "Advanced Hinglish" },
      },
    },
  ],
  diagnostic_questions: [
    {
      question_id: "Q1",
      en: "What is the SI unit of pressure?",
      hi: "दाब का SI मात्रक क्या है?",
      options_en: ["Pascal", "Newton"],
      correct_index: 0,
      hints_en: ["H1: Force per unit area.", "H2: Named after Blaise Pascal."],
      misconceptions_en: ["", "Misconception: Newton is force, not pressure."],
    },
  ],
};

const playerHiHtml = vmhMod.renderKpackViewerHtml(sampleKpack, {
  lang: "hi",
  tier: "tier_2_standard",
  hintSteps: { Q1: 1 },
  answers: { Q1: 1 },
});
assert.ok(playerHiHtml.includes("मानक HI"), "HI Tier 2 script must render");
assert.ok(playerHiHtml.includes("Hint (1/2)") && playerHiHtml.includes("H1: Force per unit area."), "Progressive hint 1 must render");
assert.ok(playerHiHtml.includes("Misconception: Newton is force, not pressure."), "Wrong answer must render misconception feedback");

const playerOkHtml = vmhMod.renderKpackViewerHtml(sampleKpack, {
  lang: "en",
  tier: "tier_1_foundational",
  answers: { Q1: 0 },
});
assert.ok(playerOkHtml.includes("Correct! Grounded in the textbook concept."), "Correct answer must render grounded confirmation");
