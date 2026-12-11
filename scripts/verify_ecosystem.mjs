import { spawnSync } from "node:child_process";
import { resolvePythonBin } from "./lib/python_bin.mjs";

const pythonBin = resolvePythonBin();

const checks = [
  ["Studio Book Compile HTTP", "node", ["tests/test_studio_book_compile_http.mjs"]],
  ["K-12 Curriculum & Seva HTTP", "node", ["tests/test_k12_curriculum_http.mjs"]],
  ["HITL Review HTTP", "node", ["tests/test_hitl_review_http.mjs"]],
  ["HITL Sync Replay HTTP", "node", ["tests/test_hitl_sync_replay_http.mjs"]],
  ["PWA SW Precache & Merkle", "node", ["tests/test_phase_fg_offline_pwa_sw_precache.mjs"]],
  ["K-12 Ecosystem Audit", "node", ["scripts/audit_k12_ecosystem.mjs"]],
  [
    "Teacher CoPilot Python Unit Tests",
    pythonBin,
    ["-m", "unittest", "tests/test_phase_g4_knowledge_graph_and_teacher_copilot.py"],
    { PYTHONPATH: "src" },
  ],
  [
    "Teacher CoPilot 28-Point QA",
    "node",
    [
      "Aasha-AI/aasha-pipeline-with-master-json/qa/run_qa.js",
      "Aasha-AI/aasha-pipeline-with-master-json/output/g4_teacher_copilot/Teacher_Facilitator_CoPilot_v5.html",
    ],
  ],
  ["Planning SSOT Reconciliation", "node", ["scripts/reconcile_planning_ssot.mjs"]],
];

for (const [label, cmd, args, extraEnv] of checks) {
  console.log(`\n=== [VERIFY] ${label} ===`);
  const res = spawnSync(cmd, args, {
    stdio: "inherit",
    env: { ...process.env, ...(extraEnv || {}) },
  });
  if (res.status !== 0) {
    console.error(`❌ Verification failed at: ${label}`);
    process.exit(res.status || 1);
  }
}

console.log("\n✅ All 9 AASHA Learning Ecosystem verification suites PASSED.");
