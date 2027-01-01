import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { resolvePythonBin } from "./lib/python_bin.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, "..");
const PYTHON_BIN = resolvePythonBin(ROOT_DIR);

const checks = [
  ["Live Platform Boot & Deploy HTTP", "node", ["tests/test_platform_boot_and_deploy_http.mjs"]],
  ["Studio Book Compile HTTP", "node", ["--loader", "./tests/esm_offline_server_loader.mjs", "tests/test_studio_book_compile_http.mjs"]],
  ["K-12 Curriculum & Seva HTTP", "node", ["--loader", "./tests/esm_offline_server_loader.mjs", "tests/test_k12_curriculum_http.mjs"]],
  ["HITL Review HTTP", "node", ["--loader", "./tests/esm_offline_server_loader.mjs", "tests/test_hitl_review_http.mjs"]],
  ["HITL Sync Replay HTTP", "node", ["--loader", "./tests/esm_offline_server_loader.mjs", "tests/test_hitl_sync_replay_http.mjs"]],
  ["Resilience Queues Feature", "node", ["tests/test_resilience_queues_feature.mjs"]],
  ["Field Rollout Feature", "node", ["tests/test_field_rollout_feature.mjs"]],
  ["Cold-Boot & MVP Release Feature", "node", ["tests/test_cold_boot_release_feature.mjs"]],
  ["Solar OG & Hachi Feature", "node", ["tests/test_solar_og_hachi_feature.mjs"]],
  ["Attendance & Dignity Feature", "node", ["tests/test_attendance_dignity_feature.mjs"]],
  ["Weekly SW Cache Feature", "node", ["tests/test_weekly_sw_cache_feature.mjs"]],
  ["Peer Voice & Parent QR Feature", "node", ["tests/test_peer_voice_qr_feature.mjs"]],
  ["Verified Modules Hub Feature", "node", ["tests/test_verified_modules_hub_feature.mjs"]],
  ["PWA SW Precache & Merkle", "node", ["tests/test_phase_fg_offline_pwa_sw_precache.mjs"]],
  ["K-12 Ecosystem Audit", "node", ["scripts/audit_k12_ecosystem.mjs"]],
  ["Anti-Reward-Hacking & Game Rules Gate", "node", ["tests/test_anti_reward_hack_and_game_rules.mjs"]],
  ["Anti-Reward-Hacking Cryptographic Receipt", "node", ["scripts/anti_reward_hack_gate.mjs"]],
  [
    "Windows Mirror & Kaggle Dispatch",
    PYTHON_BIN,
    ["-m", "unittest", "discover", "-s", "tests", "-p", "test_reconcile_windows_mirror.py"],
    { PYTHONPATH: "." },
  ],
  [
    "Full-System Telegram & n8n Loop Notifier",
    PYTHON_BIN,
    ["-m", "unittest", "discover", "-s", "tests", "-p", "test_telegram_loop_notifier.py"],
    { PYTHONPATH: "." },
  ],
  [
    "Kolibri Colab Harvester & n8n HITL",
    PYTHON_BIN,
    ["-m", "unittest", "discover", "-s", "tests", "-p", "test_kolibri_colab_harvester.py"],
    { PYTHONPATH: "." },
  ],
  [
    "Gurukul Dataset Ingestor",
    PYTHON_BIN,
    ["-m", "unittest", "discover", "-s", "tests", "-p", "test_gurukul_dataset_ingestor.py"],
    { PYTHONPATH: "." },
  ],
  [
    "Teacher CoPilot Python Unit Tests",
    PYTHON_BIN,
    ["-m", "unittest", "discover", "-s", "tests", "-p", "test_phase_g4_knowledge_graph_and_teacher_copilot.py"],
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
];

for (const [label, cmd, args, extraEnv] of checks) {
  console.log(`\n=== [VERIFY] ${label} ===`);
  const res = spawnSync(cmd, args, {
    stdio: "inherit",
    env: { ...process.env, ...(extraEnv || {}) },
  });
  if (res.status !== 0) {
    console.error(`❌ Verification failed at: ${label}`);
    if (process.env.TELEGRAM_BOT_TOKEN && process.env.AASHA_SUPERADMIN_TELEGRAM_CHAT_ID) {
      spawnSync("python3", ["scripts/telegram_loop_notifier.py", "--status", "FAIL", "--summary", `Failed at: ${label}`], { stdio: "inherit", env: { ...process.env, PYTHONPATH: "." } });
    }
    process.exit(res.status || 1);
  }
}

if (process.env.TELEGRAM_BOT_TOKEN && process.env.AASHA_SUPERADMIN_TELEGRAM_CHAT_ID) {
  spawnSync("python3", ["scripts/telegram_loop_notifier.py", "--status", "PASS", "--summary", `All ${checks.length}/${checks.length} verification suites PASSED`], { stdio: "inherit", env: { ...process.env, PYTHONPATH: "." } });
}
console.log(`\n✅ All ${checks.length} AASHA Learning Ecosystem verification suites PASSED.`);
