#!/usr/bin/env node
/**
 * scripts/aasha_lean_5stage_compiler.mjs
 * AASHA AIOS v6.0.0 Lean 5-Stage Chapter-to-Kpack Compiler
 *
 * Stages:
 *   1. INGEST_AND_POLICY_LOCK          -> src/aasha/compiler/stage1_ingest_policy.py
 *   2. PEDAGOGICAL_AND_LLE_SYNTHESIS   -> src/aasha/compiler/stage2_pedagogy_lle.py
 *   3. MULTI_INTERACTIVE_HARVEST       -> src/aasha/compiler/stage3_interactive_harvest.py
 *   4. SELF_HEALING_QA_GATES           -> src/aasha/compiler/stage4_pack_kpack.py
 *                                         + scripts/verify-gate.mjs (--kpack)
 *                                         + src/aasha/compiler/ast_self_heal.py (max_attempts=2)
 *   5. STRICT_ADMIN_RELEASE_AND_DELTA_SYNC -> HITL_REVIEW_QUEUE/<chapter>.kpack & .review_manifest.json
 */

import { execFileSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { resolvePythonBin } from './lib/python_bin.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');

export const COMPILER_VERSION = '6.0.0';
export const MAX_KPACK_BYTES = 15_728_640; // 15 MiB .kpack ceiling
export const MAX_SELF_HEAL_ATTEMPTS = 2;

export const STAGES = [
  'INGEST_AND_POLICY_LOCK',
  'PEDAGOGICAL_AND_LLE_SYNTHESIS',
  'MULTI_INTERACTIVE_HARVEST',
  'SELF_HEALING_QA_GATES',
  'STRICT_ADMIN_RELEASE_AND_DELTA_SYNC',
];

function sha256File(filePath) {
  return crypto.createHash('sha256').update(fs.readFileSync(filePath)).digest('hex');
}

function runPythonStage(scriptName, payload) {
  const pythonBin = resolvePythonBin(ROOT_DIR);
  const scriptPath = path.join(ROOT_DIR, 'src', 'aasha', 'compiler', scriptName);
  const stdout = execFileSync(pythonBin, [scriptPath], {
    cwd: ROOT_DIR,
    input: JSON.stringify(payload),
    encoding: 'utf-8',
    maxBuffer: 64 * 1024 * 1024,
    env: {
      ...process.env,
      PYTHONPATH: [ROOT_DIR, path.join(ROOT_DIR, 'src')].join(path.delimiter),
    },
  });
  return JSON.parse(stdout);
}

function runVerifyGateKpack(kpackPath) {
  const gateScript = path.join(ROOT_DIR, 'scripts', 'verify-gate.mjs');
  try {
    const stdout = execFileSync(process.execPath, [gateScript, kpackPath, '--kpack'], {
      cwd: ROOT_DIR,
      encoding: 'utf-8',
      maxBuffer: 64 * 1024 * 1024,
    });
    const parsed = JSON.parse(stdout);
    return { ok: Boolean(parsed.ok), result: parsed };
  } catch (err) {
    let parsed = null;
    if (err.stdout) {
      try {
        parsed = JSON.parse(String(err.stdout));
      } catch {
        parsed = null;
      }
    }
    return {
      ok: false,
      result: parsed,
      error: err.message,
    };
  }
}

export async function compileChapterToKpack(jobConfig = {}) {
  const chapterId = String(jobConfig.chapterId || jobConfig.chapter_id || 'demo_chapter').trim();
  const queueDir = jobConfig.hitlQueueDir || path.join(ROOT_DIR, 'HITL_REVIEW_QUEUE');
  fs.mkdirSync(queueDir, { recursive: true });

  const kpackPath = path.join(queueDir, `${chapterId}.kpack`);
  const manifestPath = path.join(queueDir, `${chapterId}.review_manifest.json`);

  // Stage 1: INGEST_AND_POLICY_LOCK
  const stage1 = runPythonStage('stage1_ingest_policy.py', {
    ...jobConfig,
    chapter_id: chapterId,
    max_kpack_bytes: MAX_KPACK_BYTES,
  });

  // Stage 2: PEDAGOGICAL_AND_LLE_SYNTHESIS
  const stage2 = runPythonStage('stage2_pedagogy_lle.py', {
    chapter_id: chapterId,
    stage1,
    job_config: jobConfig,
  });

  // Stage 3: MULTI_INTERACTIVE_HARVEST
  const registryPath = jobConfig.registryPath || path.join(ROOT_DIR, 'Aasha-AI', 'experience_registry', 'registry.json');
  let registry = [];
  if (fs.existsSync(registryPath)) {
    try {
      registry = JSON.parse(fs.readFileSync(registryPath, 'utf-8'));
    } catch {
      registry = [];
    }
  }
  const stage3 = runPythonStage('stage3_interactive_harvest.py', {
    tln_nodes: stage1.tln_nodes || stage1.tlnNodes || jobConfig.tlnNodes || [],
    registry,
    allow_fallback: jobConfig.allowFallback !== false,
  });

  // Stage 4: SELF_HEALING_QA_GATES
  const stage4Pack = runPythonStage('stage4_pack_kpack.py', {
    chapter_id: chapterId,
    stage1,
    stage2,
    stage3,
    output_path: kpackPath,
    max_bytes: MAX_KPACK_BYTES,
  });

  if (stage4Pack.serialized && !fs.existsSync(kpackPath)) {
    fs.writeFileSync(kpackPath, stage4Pack.serialized, 'utf-8');
  }

  let gate = runVerifyGateKpack(kpackPath);
  let attempts = 0;

  while (!gate.ok && attempts < MAX_SELF_HEAL_ATTEMPTS) {
    attempts += 1;
    runPythonStage('ast_self_heal.py', {
      kpack_path: kpackPath,
      attempt: attempts,
      max_attempts: MAX_SELF_HEAL_ATTEMPTS,
      gate_result: gate.result || { error: gate.error },
    });
    gate = runVerifyGateKpack(kpackPath);
  }

  if (!gate.ok) {
    throw new Error(
      `[SELF_HEALING_QA_GATES] verify-gate.mjs --kpack failed after ${attempts} ast_self_heal.py attempts: ${JSON.stringify(gate.result || gate.error)}`
    );
  }

  const bundleBytes = fs.statSync(kpackPath).size;
  if (bundleBytes > MAX_KPACK_BYTES) {
    throw new Error(`[SELF_HEALING_QA_GATES] .kpack exceeds 15 MiB ceiling (${bundleBytes} > ${MAX_KPACK_BYTES})`);
  }

  // Stage 5: STRICT_ADMIN_RELEASE_AND_DELTA_SYNC
  const manifest = {
    compiler_version: COMPILER_VERSION,
    stages: STAGES,
    chapter_id: chapterId,
    release_status: 'PENDING_REVIEW',
    kpack_file: path.basename(kpackPath),
    kpack_sha256: sha256File(kpackPath),
    bundle_bytes: bundleBytes,
    max_bundle_bytes: MAX_KPACK_BYTES,
    ast_self_heal_attempts: attempts,
    verify_gate: gate.result,
    generated_at: new Date().toISOString(),
  };

  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2), 'utf-8');

  return {
    ok: true,
    version: COMPILER_VERSION,
    stages: STAGES,
    chapterId,
    release_status: manifest.release_status,
    kpackPath,
    manifestPath,
    bundleBytes,
    attempts,
    stage3Stats: stage3.stats || null,
  };
}

const isMain = Boolean(
  process.argv[1] && path.resolve(process.argv[1]).toLowerCase() === path.resolve(__filename).toLowerCase()
);

if (isMain) {
  const args = process.argv.slice(2);
  const getArg = (names) => {
    for (const n of names) {
      const idx = args.indexOf(n);
      if (idx !== -1 && args[idx + 1]) return args[idx + 1];
    }
    return undefined;
  };
  const chapterId = getArg(['--chapter', '--chapterId']) || 'demo_chapter';
  const pdfPath = getArg(['--pdf', '--pdfPath']);
  const subject = getArg(['--subject']);
  compileChapterToKpack({ chapterId, pdfPath, subject })
    .then((res) => {
      console.log(JSON.stringify(res, null, 2));
    })
    .catch((err) => {
      console.error('[aasha_lean_5stage_compiler] Failed:', err.message);
      process.exit(1);
    });
}
