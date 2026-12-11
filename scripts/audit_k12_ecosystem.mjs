import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const MAX_CHILD_HTML_BYTES = 20_971_520; // 20 MiB
const URL_SCAN_RE = /https?:\/\/[^\s"'<>)]+/gi;
const W3C_XMLNS_RE = /^http:\/\/www\.w3\.org\/(2000\/svg|1999\/xhtml|1999\/xlink|XML\/1998\/namespace)$/i;
const TEMPLATE_LEAK_STRING = 'Maths · Class 8 · Ch 11';
const REQUIRED_ARENA_TOKENS = [
  'aasha-mission-map',
  'aasha-word-panel',
  '__TEAS_LOG',
  'AASHA_PERSEUS',
];
const REQUIRED_SW_ROUTES = [
  '/api/k12-curriculum',
  '/api/k12-curriculum/stats',
  '/api/k12-curriculum/teas-telemetry/export-pack',
  '/api/k12-curriculum/teas-telemetry/low-mastery',
  '/api/k12-curriculum/remediation-worksheets',
  '/api/hitl-arena/reviews',
  '/api/studio/pdf-compile-jobs',
  '/api/student/custom-pdf-mastery/export-pack',
  '/api/sync/export-custom-pdf-cohort-pack',
  '/api/studio/lan-pack-shares',
  '/api/studio/batch-benchmarks',
  '/api/student/stu_local_01/seva-certificate',
];

function sha256File(filePath) {
  return crypto.createHash('sha256').update(fs.readFileSync(filePath)).digest('hex');
}

function findExternalUrls(html) {
  const matches = html.match(URL_SCAN_RE) || [];
  return matches.filter((u) => !W3C_XMLNS_RE.test(u));
}

export async function auditK12Ecosystem(repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')) {
  const root = path.resolve(repoRoot);
  const failures = [];

  // 1. Verify HITL_REVIEW_QUEUE/K12_CURRICULUM_INDEX.json
  const indexPath = path.join(root, 'HITL_REVIEW_QUEUE', 'K12_CURRICULUM_INDEX.json');
  let indexData = null;
  let chapters = [];
  if (!fs.existsSync(indexPath)) {
    failures.push(`Missing curriculum index: ${indexPath}`);
  } else {
    try {
      indexData = JSON.parse(fs.readFileSync(indexPath, 'utf-8'));
      chapters = Array.isArray(indexData.chapters) ? indexData.chapters : [];
      if (chapters.length !== 28) {
        failures.push(`Expected 28 chapters in K12_CURRICULUM_INDEX.json, found ${chapters.length}`);
      }
      if (indexData.all_passed !== true) {
        failures.push(`Expected K12_CURRICULUM_INDEX.json all_passed === true, got ${indexData.all_passed}`);
      }
      const gradesFound = new Set(chapters.map((c) => Number(c.grade)));
      for (let g = 1; g <= 12; g += 1) {
        if (!gradesFound.has(g)) {
          failures.push(`Grade ${g} is not covered in K12_CURRICULUM_INDEX.json chapters`);
        }
      }
    } catch (err) {
      failures.push(`Failed to parse K12_CURRICULUM_INDEX.json: ${err.message}`);
    }
  }

  // 2. Verify all 28 HITL_REVIEW_QUEUE/NCERT-*_Arena.html files
  let chaptersChecked = 0;
  for (const chapter of chapters) {
    const bundleName = chapter.hitl_bundle || `${chapter.chapter_id}_Arena.html`;
    const arenaPath = path.join(root, 'HITL_REVIEW_QUEUE', bundleName);
    if (!fs.existsSync(arenaPath)) {
      failures.push(`Missing arena HTML: HITL_REVIEW_QUEUE/${bundleName}`);
      continue;
    }
    chaptersChecked += 1;
    const stat = fs.statSync(arenaPath);
    if (stat.size > MAX_CHILD_HTML_BYTES) {
      failures.push(`Arena HTML exceeds 20 MiB (${stat.size} bytes): ${bundleName}`);
    }
    const html = fs.readFileSync(arenaPath, 'utf-8');
    const extUrls = findExternalUrls(html);
    if (extUrls.length > 0) {
      failures.push(`External http(s) URL found in ${bundleName}: ${extUrls[0]}`);
    }
    if (html.includes(TEMPLATE_LEAK_STRING)) {
      failures.push(`Template leakage "${TEMPLATE_LEAK_STRING}" found in ${bundleName}`);
    }
    for (const token of REQUIRED_ARENA_TOKENS) {
      if (!html.includes(token)) {
        failures.push(`Missing required token "${token}" in ${bundleName}`);
      }
    }
  }

  // 3. Verify Teacher_Facilitator_CoPilot_v5.html
  const copilotRelPath = 'Aasha-AI/aasha-pipeline-with-master-json/output/g4_teacher_copilot/Teacher_Facilitator_CoPilot_v5.html';
  const copilotPath = path.join(root, copilotRelPath);
  let teacherCopilotChecked = false;
  if (!fs.existsSync(copilotPath)) {
    failures.push(`Missing Teacher Facilitator CoPilot HTML: ${copilotRelPath}`);
  } else {
    teacherCopilotChecked = true;
    const stat = fs.statSync(copilotPath);
    if (stat.size > MAX_CHILD_HTML_BYTES) {
      failures.push(`Teacher CoPilot HTML exceeds 20 MiB (${stat.size} bytes)`);
    }
    const html = fs.readFileSync(copilotPath, 'utf-8');
    const extUrls = findExternalUrls(html);
    if (extUrls.length > 0) {
      failures.push(`External http(s) URL found in ${copilotRelPath}: ${extUrls[0]}`);
    }
    if (!html.includes('teacher-hitl-review-queue')) {
      failures.push(`Missing "teacher-hitl-review-queue" in ${copilotRelPath}`);
    }
  }

  // 4. Verify sw_cache_manifest.json
  const manifestRelPath = 'Aasha-AI/aasha-student-pwa/src/sw_cache_manifest.json';
  const manifestPath = path.join(root, manifestRelPath);
  let swAssetsChecked = 0;
  let merkleRoot = null;
  if (!fs.existsSync(manifestPath)) {
    failures.push(`Missing SW cache manifest: ${manifestRelPath}`);
  } else {
    try {
      const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
      const assets = Array.isArray(manifest.assets) ? manifest.assets : [];
      swAssetsChecked = assets.length;

      for (const asset of assets) {
        const fullPath = path.join(root, asset.rel_path);
        if (!fs.existsSync(fullPath)) {
          failures.push(`Missing SW precache asset: ${asset.rel_path}`);
          continue;
        }
        const stat = fs.statSync(fullPath);
        if (stat.size !== asset.size_bytes) {
          failures.push(`Size mismatch for ${asset.rel_path}: expected ${asset.size_bytes}, got ${stat.size}`);
        }
        const actualSha = sha256File(fullPath);
        if (actualSha !== asset.sha256) {
          failures.push(`SHA-256 mismatch for ${asset.rel_path}: expected ${asset.sha256}, got ${actualSha}`);
        }
      }

      const sortedConcat = [...assets]
        .sort((a, b) => (a.rel_path < b.rel_path ? -1 : a.rel_path > b.rel_path ? 1 : 0))
        .map((a) => a.sha256)
        .join('');
      merkleRoot = crypto.createHash('sha256').update(sortedConcat, 'utf-8').digest('hex');
      if (merkleRoot !== manifest.merkle_root_sha256) {
        failures.push(`Merkle root mismatch: expected ${manifest.merkle_root_sha256}, got ${merkleRoot}`);
      }
    } catch (err) {
      failures.push(`Failed to verify sw_cache_manifest.json: ${err.message}`);
    }
  }

  // 5. Verify sw.js PRECACHE_ASSETS
  const swRelPath = 'Aasha-AI/aasha-student-pwa/sw.js';
  const swPath = path.join(root, swRelPath);
  let swRoutesChecked = 0;
  if (!fs.existsSync(swPath)) {
    failures.push(`Missing Service Worker: ${swRelPath}`);
  } else {
    try {
      const swMod = await import(pathToFileURL(swPath).href);
      const precache = Array.isArray(swMod.PRECACHE_ASSETS) ? swMod.PRECACHE_ASSETS : [];
      const precacheSet = new Set(precache);

      for (const route of REQUIRED_SW_ROUTES) {
        if (!precacheSet.has(route)) {
          failures.push(`Missing route "${route}" in sw.js PRECACHE_ASSETS`);
        } else {
          swRoutesChecked += 1;
        }
      }

      for (const chapter of chapters) {
        const route = `/hitl-arena/${chapter.chapter_id}`;
        if (!precacheSet.has(route)) {
          failures.push(`Missing chapter route "${route}" in sw.js PRECACHE_ASSETS`);
        } else {
          swRoutesChecked += 1;
        }
      }

      const featureDir = path.join(root, 'Aasha-AI/aasha-student-pwa/src/features');
      if (fs.existsSync(featureDir)) {
        for (const f of fs.readdirSync(featureDir).filter((n) => n.endsWith('.js'))) {
          const featureRoute = `/src/features/${f}`;
          if (!precacheSet.has(featureRoute)) {
            failures.push(`Missing feature module "${featureRoute}" in sw.js PRECACHE_ASSETS`);
          }
        }
      }
    } catch (err) {
      failures.push(`Failed to import sw.js: ${err.message}`);
    }
  }

  return {
    passed: failures.length === 0,
    repoRoot: root,
    chaptersChecked,
    gradesCovered: indexData?.grades_covered?.length ?? 0,
    teacherCopilotChecked,
    swAssetsChecked,
    swRoutesChecked,
    merkleRoot,
    failures,
  };
}

const isDirectRun =
  process.argv[1] &&
  path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));

if (isDirectRun) {
  const result = await auditK12Ecosystem();
  console.log(JSON.stringify(result, null, 2));
  process.exit(result.passed ? 0 : 1);
}
