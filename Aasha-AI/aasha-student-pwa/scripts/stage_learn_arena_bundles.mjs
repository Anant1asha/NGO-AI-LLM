import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { LEARN_ARENA_26_BUNDLES } from '../sw.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const pwaRoot = path.resolve(__dirname, '..');
const repoRoot = path.resolve(pwaRoot, '..', '..');

const SOURCE_DIRS = [
  path.join(repoRoot, 'Aasha-AI', 'aasha-pipeline-with-master-json', 'output', 'g3_10chapter_pack'),
  path.join(repoRoot, 'Aasha-AI', 'aasha-pipeline-with-master-json', 'output', 'g36_ncvet_psscive_pack'),
];
const TARGET_DIR = path.join(pwaRoot, 'chapters');

const checkOnly = process.argv.includes('--check-only');

/**
 * Resolve a bundle filename from the approved source packs.
 * @param {string} filename
 * @returns {string | null}
 */
function resolveSourceFile(filename) {
  for (const dir of SOURCE_DIRS) {
    const candidate = path.join(dir, filename);
    if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) {
      return candidate;
    }
  }
  return null;
}

/**
 * Compute SHA-256 hex digest for a file.
 * @param {string} filePath
 * @returns {string}
 */
function sha256File(filePath) {
  const hash = crypto.createHash('sha256');
  hash.update(fs.readFileSync(filePath));
  return hash.digest('hex');
}

const missing = [];
const resolved = [];

for (const entry of LEARN_ARENA_26_BUNDLES) {
  const filename = path.basename(entry);
  const src = resolveSourceFile(filename);
  if (!src) {
    missing.push(entry);
  } else {
    resolved.push({ entry, filename, src });
  }
}

if (missing.length > 0) {
  console.error(`[stage_learn_arena_bundles] MISSING ${missing.length}/${LEARN_ARENA_26_BUNDLES.length} bundle(s):`);
  for (const m of missing) console.error(`  - ${m}`);
  process.exit(1);
}

if (!checkOnly) {
  fs.mkdirSync(TARGET_DIR, { recursive: true });
}

let totalBytes = 0;
const countsByPack = {};
for (const item of resolved) {
  const packName = path.basename(path.dirname(item.src));
  countsByPack[packName] = (countsByPack[packName] || 0) + 1;
  totalBytes += fs.statSync(item.src).size;
  if (!checkOnly) {
    const dest = path.join(TARGET_DIR, item.filename);
    fs.copyFileSync(item.src, dest);
    const srcHash = sha256File(item.src);
    const dstHash = sha256File(dest);
    if (srcHash !== dstHash) {
      console.error(`[stage_learn_arena_bundles] SHA-256 mismatch after copy for ${item.filename}`);
      process.exit(1);
    }
  }
}

const modeLabel = checkOnly ? 'CHECK PASS' : 'STAGED';
console.log(
  `[stage_learn_arena_bundles] ${modeLabel}: ${resolved.length}/${LEARN_ARENA_26_BUNDLES.length} bundles ` +
  `(${(totalBytes / (1024 * 1024)).toFixed(2)} MiB) from ${JSON.stringify(countsByPack)}` +
  (checkOnly ? '' : ` -> ${path.relative(repoRoot, TARGET_DIR)}`)
);
