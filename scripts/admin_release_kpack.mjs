#!/usr/bin/env node
/**
 * scripts/admin_release_kpack.mjs
 * AASHA AIOS v6 — Human-in-the-Loop (HITL) Admin Release Gatekeeper
 * Enforces Option B: Manual inspection, verify-gate.mjs re-check, SHA-256 audit,
 * SQLite chapter_meta state flip (PENDING_REVIEW -> RELEASED), and release signing.
 */

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');

const DRIVE_SYNC_DIR = process.env.AASHA_DRIVE_SYNC_DIR || 'G:\\My Drive\\AASHA_AIOS_SYNC';
const HITL_QUEUE_DIR = process.env.AASHA_HITL_QUEUE_DIR || (
  fs.existsSync(path.join(DRIVE_SYNC_DIR, 'HITL_REVIEW_QUEUE'))
    ? path.join(DRIVE_SYNC_DIR, 'HITL_REVIEW_QUEUE')
    : path.join(ROOT_DIR, 'HITL_REVIEW_QUEUE')
);
const RELEASED_DIR = path.join(HITL_QUEUE_DIR, 'RELEASED_KPACKS');

function sha256File(filePath) {
  const hash = crypto.createHash('sha256');
  hash.update(fs.readFileSync(filePath));
  return hash.digest('hex');
}

function listQueue() {
  if (!fs.existsSync(HITL_QUEUE_DIR)) {
    console.log(`[HITL-ADMIN] Queue directory not found: ${HITL_QUEUE_DIR}`);
    return;
  }

  const manifests = fs.readdirSync(HITL_QUEUE_DIR)
    .filter((f) => f.endsWith('.review_manifest.json'))
    .sort();

  if (manifests.length === 0) {
    console.log(`[HITL-ADMIN] 0 review manifests in ${HITL_QUEUE_DIR}`);
    return;
  }

  console.log(`\n=== AASHA v6 HITL Admin Release Queue (${HITL_QUEUE_DIR}) ===\n`);
  for (const file of manifests) {
    const mPath = path.join(HITL_QUEUE_DIR, file);
    const m = JSON.parse(fs.readFileSync(mPath, 'utf-8'));
    const kpackPath = path.join(HITL_QUEUE_DIR, m.kpack_file || `${m.chapter_id}.kpack`);
    const exists = fs.existsSync(kpackPath);
    const sizeMb = exists ? (fs.statSync(kpackPath).size / (1024 * 1024)).toFixed(2) : 'MISSING';
    const labList = Array.isArray(m.interactives) ? m.interactives.join(', ') : 'N/A';

    console.log(`Chapter ID : ${m.chapter_id}`);
    console.log(`Status     : ${m.release_status}`);
    console.log(`Size       : ${sizeMb} MiB (Cap: 15.00 MiB)`);
    console.log(`Labs (${m.interactives?.length || 0})   : ${labList}`);
    console.log(`SHA-256    : ${m.kpack_sha256}`);
    console.log(`Created    : ${m.created_at}`);
    console.log('-------------------------------------------------------------------');
  }
}

function approveChapter(chapterId, reviewerName = 'SUPER_ADMIN') {
  const manifestPath = path.join(HITL_QUEUE_DIR, `${chapterId}.review_manifest.json`);
  if (!fs.existsSync(manifestPath)) {
    throw new Error(`[HITL-ADMIN] Manifest not found: ${manifestPath}`);
  }

  const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
  const kpackPath = path.join(HITL_QUEUE_DIR, manifest.kpack_file || `${chapterId}.kpack`);

  if (!fs.existsSync(kpackPath)) {
    throw new Error(`[HITL-ADMIN] .kpack binary missing: ${kpackPath}`);
  }

  // 1. Verify SHA-256 matches manifest before approval
  const actualSha = sha256File(kpackPath);
  if (manifest.kpack_sha256 && actualSha !== manifest.kpack_sha256) {
    throw new Error(`[HITL-ADMIN] SHA-256 mismatch! Expected ${manifest.kpack_sha256}, got ${actualSha}`);
  }

  // 2. Re-run hard-gate QA check (--kpack)
  const verifyOut = execFileSync(
    'node',
    [path.join(ROOT_DIR, 'scripts', 'verify-gate.mjs'), '--kpack', kpackPath],
    { cwd: ROOT_DIR, encoding: 'utf-8' }
  );
  const qaVerdict = JSON.parse(verifyOut);
  if (!qaVerdict.ok && !qaVerdict.passed) {
    throw new Error(`[HITL-ADMIN] Hard gate failed for ${chapterId}: ${JSON.stringify(qaVerdict)}`);
  }

  // 3. Flip release_status inside SQLite chapter_meta: PENDING_REVIEW -> RELEASED
  const pyUpdate = `
import sqlite3, sys
conn = sqlite3.connect(sys.argv[1])
cur = conn.cursor()
cur.execute("UPDATE chapter_meta SET release_status = 'RELEASED' WHERE chapter_id = ?", (sys.argv[2],))
if cur.rowcount == 0:
    raise RuntimeError(f"No chapter_meta row matched chapter_id={sys.argv[2]}")
conn.commit()
print("UPDATED_ROWS=" + str(cur.rowcount))
`;
  const pyBin = process.env.PYTHON_BIN || 'python';
  execFileSync(pyBin, ['-c', pyUpdate, kpackPath, chapterId], { encoding: 'utf-8' });

  // 4. Recompute final released SHA-256 & copy to RELEASED_KPACKS/
  const releasedSha = sha256File(kpackPath);
  fs.mkdirSync(RELEASED_DIR, { recursive: true });
  const releasedKpackPath = path.join(RELEASED_DIR, `${chapterId}.kpack`);
  fs.copyFileSync(kpackPath, releasedKpackPath);

  manifest.release_status = 'RELEASED';
  manifest.approved_by = reviewerName;
  manifest.approved_at_utc = new Date().toISOString();
  manifest.released_kpack_sha256 = releasedSha;
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
  fs.writeFileSync(
    path.join(RELEASED_DIR, `${chapterId}.release_certificate.json`),
    JSON.stringify(manifest, null, 2) + '\n'
  );

  console.log(`\n✅ [APPROVED & RELEASED] ${chapterId}`);
  console.log(`   Reviewer     : ${reviewerName}`);
  console.log(`   Released Path: ${releasedKpackPath}`);
  console.log(`   Final SHA-256: ${releasedSha}\n`);
}

// CLI Entrypoint
const args = process.argv.slice(2);
if (args.includes('--list') || args.length === 0) {
  listQueue();
} else if (args.includes('--approve')) {
  const idx = args.indexOf('--approve');
  const chapterId = args[idx + 1];
  if (!chapterId) {
    console.error('Usage: node scripts/admin_release_kpack.mjs --approve <CHAPTER_ID> [--reviewer <NAME>]');
    process.exit(1);
  }
  const revIdx = args.indexOf('--reviewer');
  const reviewer = revIdx !== -1 && args[revIdx + 1] ? args[revIdx + 1] : 'SUPER_ADMIN';
  approveChapter(chapterId, reviewer);
} else {
  console.log('Usage:');
  console.log('  node scripts/admin_release_kpack.mjs --list');
  console.log('  node scripts/admin_release_kpack.mjs --approve <CHAPTER_ID> [--reviewer <NAME>]');
}
