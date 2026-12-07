import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const pcPath = path.join(repoRoot, 'PC_ANTIGRAVITY_STATE.json');
const colabPath = path.join(repoRoot, 'COLAB_ANTIGRAVITY_STATE.json');
const reportPath = path.join(repoRoot, 'AASHA_16_STAGE_LAST_EXECUTION_REPORT.json');
const manifestPath = path.join(repoRoot, 'Aasha-AI/aasha-student-pwa/src/sw_cache_manifest.json');
const k12IndexPath = path.join(repoRoot, 'HITL_REVIEW_QUEUE/K12_CURRICULUM_INDEX.json');

for (const p of [pcPath, colabPath, reportPath, manifestPath, k12IndexPath]) {
  if (!fs.existsSync(p)) {
    console.error(`[lint_superbrain_parity] Missing required state file: ${path.relative(repoRoot, p)}`);
    process.exit(1);
  }
}

const pc = JSON.parse(fs.readFileSync(pcPath, 'utf-8'));
const colab = JSON.parse(fs.readFileSync(colabPath, 'utf-8'));
const report = JSON.parse(fs.readFileSync(reportPath, 'utf-8'));
const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
const k12Index = JSON.parse(fs.readFileSync(k12IndexPath, 'utf-8'));

const errors = [];
if (pc.sw_merkle_root && colab.sw_merkle_root && pc.sw_merkle_root !== colab.sw_merkle_root) {
  errors.push(`PC vs Colab sw_merkle_root mismatch: ${pc.sw_merkle_root} != ${colab.sw_merkle_root}`);
}
if (manifest.merkle_root_sha256 && report.sw_merkle_root && manifest.merkle_root_sha256 !== report.sw_merkle_root) {
  errors.push(`SW manifest vs execution report merkle mismatch: ${manifest.merkle_root_sha256} != ${report.sw_merkle_root}`);
}
if (!Array.isArray(k12Index.chapters) || k12Index.chapters.length < 28) {
  errors.push(`Expected >= 28 chapters in K12_CURRICULUM_INDEX.json, found ${k12Index.chapters?.length ?? 0}`);
}

if (errors.length > 0) {
  console.error('[lint_superbrain_parity] Parity check failed:', errors);
  process.exit(1);
}

console.log(`✅ [lint_superbrain_parity] Clean: ${k12Index.chapters.length} K-12 chapters, SW Merkle ${manifest.merkle_root_sha256?.slice(0, 16)}... in parity.`);
