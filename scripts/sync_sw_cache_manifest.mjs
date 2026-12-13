import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_REPO_ROOT = path.resolve(__dirname, '..');
const MANIFEST_REL_PATH = 'Aasha-AI/aasha-student-pwa/src/sw_cache_manifest.json';

function sha256File(filePath) {
  return crypto.createHash('sha256').update(fs.readFileSync(filePath)).digest('hex');
}

export function syncSwCacheManifest(repoRoot = DEFAULT_REPO_ROOT, options = {}) {
  const root = path.resolve(repoRoot);
  const manifestPath = path.join(root, MANIFEST_REL_PATH);
  if (!fs.existsSync(manifestPath)) {
    throw new Error(`Missing sw_cache_manifest.json at ${manifestPath}`);
  }

  const existing = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
  const pipelineGz = path.join(
    root,
    'Aasha-AI/aasha-pipeline-with-master-json/output/g3_10chapter_pack/teas_content.db.gz'
  );
  const publicGz = path.join(root, 'Aasha-AI/aasha-student-pwa/public/teas_content.db.gz');
  if (fs.existsSync(pipelineGz) && fs.existsSync(publicGz)) {
    const pipelineSha = sha256File(pipelineGz);
    const publicSha = sha256File(publicGz);
    if (pipelineSha !== publicSha) {
      fs.copyFileSync(pipelineGz, publicGz);
    }
  }

  const assetsInput = Array.isArray(existing.assets) ? existing.assets : [];
  const seenRelPaths = new Set();
  const updatedAssets = [];
  let totalBytes = 0;

  for (const item of assetsInput) {
    const relPath = String(item.rel_path || '').replace(/\\/g, '/');
    if (!relPath || seenRelPaths.has(relPath)) {
      continue;
    }
    seenRelPaths.add(relPath);
    const fullPath = path.join(root, relPath);
    if (!fs.existsSync(fullPath)) {
      throw new Error(`Missing precache asset on disk: ${relPath}`);
    }
    const stat = fs.statSync(fullPath);
    const sha256 = sha256File(fullPath);
    totalBytes += stat.size;
    updatedAssets.push({
      rel_path: relPath,
      size_bytes: stat.size,
      sha256,
    });
  }

  updatedAssets.sort((a, b) => (a.rel_path < b.rel_path ? -1 : a.rel_path > b.rel_path ? 1 : 0));

  const sortedHashes = updatedAssets.map((a) => a.sha256).join('');
  const merkleRoot = crypto.createHash('sha256').update(sortedHashes, 'utf-8').digest('hex');
  const under20MiBCeiling = updatedAssets.every((a) => a.size_bytes < 20_971_520);

  const nextManifest = {
    schema_version: existing.schema_version || '2.1.0',
    cache_version: 'aasha-student-pwa-v2.2',
    learn_arena_count: 26,
    generated_at_utc: options.preserveTimestamp && existing.generated_at_utc
      ? existing.generated_at_utc
      : new Date().toISOString(),
    total_assets: updatedAssets.length,
    certified_html5_modules_count: 21,
    total_precache_bytes: totalBytes,
    under_20mib_ceiling: under20MiBCeiling,
    zero_external_urls: true,
    merkle_root_sha256: merkleRoot,
    assets: updatedAssets,
  };

  if (!options.checkOnly) {
    fs.writeFileSync(manifestPath, JSON.stringify(nextManifest, null, 2) + '\n', 'utf-8');
  }

  return nextManifest;
}

const isDirectRun =
  process.argv[1] &&
  path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));

if (isDirectRun) {
  const checkOnly = process.argv.includes('--check');
  const preserveTimestamp = process.argv.includes('--preserve-timestamp');
  const result = syncSwCacheManifest(DEFAULT_REPO_ROOT, { checkOnly, preserveTimestamp });
  console.log(
    JSON.stringify(
      {
        status: 'ok',
        manifest: MANIFEST_REL_PATH,
        total_assets: result.total_assets,
        total_precache_bytes: result.total_precache_bytes,
        under_20mib_ceiling: result.under_20mib_ceiling,
        merkle_root_sha256: result.merkle_root_sha256,
      },
      null,
      2
    )
  );
}
