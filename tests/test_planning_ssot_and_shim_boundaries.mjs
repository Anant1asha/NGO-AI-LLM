/**
 * @file tests/test_planning_ssot_and_shim_boundaries.mjs
 * @description Pure-ESM regression tests covering:
 *  1. Persistent Planning SSOT fail-closed checks (reconcile_planning_ssot.mjs)
 *  2. fastify_http_shim.mjs static-before-param routing & onClose hook invocation
 *  3. server.js 403 INVALID_STAFF_PIN across all 3 Studio endpoints,
 *     static /export-pack before /:studentId, dual-instance DB isolation,
 *     and clean Windows SQLite close/rmSync teardown.
 */

import assert from 'node:assert/strict';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { buildServer } from '../Aasha-AI/server/server.js';
import ShimFastify from './offline_shims/fastify_http_shim.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');

function runReconcile(cwd, extraArgs = '--json') {
  try {
    const stdout = execSync(`node scripts/reconcile_planning_ssot.mjs ${extraArgs}`, {
      cwd,
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    return { code: 0, stdout: stdout.trim() };
  } catch (err) {
    return {
      code: err.status ?? 1,
      stdout: String(err.stdout || '').trim(),
      stderr: String(err.stderr || '').trim(),
    };
  }
}

test('reconcile_planning_ssot fails closed on missing deliverables, commands, plan parity, and serena mismatch', () => {
  const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-ssot-reg-'));
  try {
    for (const rel of [
      'scripts/reconcile_planning_ssot.mjs',
      'package.json',
      'aasha-studio/package.json',
      'docs/planning/ACTIVE_PLAN.md',
      'docs/planning/PROGRESS_LEDGER.json',
    ]) {
      const dst = path.join(tmpRoot, rel);
      fs.mkdirSync(path.dirname(dst), { recursive: true });
      fs.copyFileSync(path.join(REPO_ROOT, rel), dst);
    }

    const ledgerPath = path.join(tmpRoot, 'docs/planning/PROGRESS_LEDGER.json');
    const planPath = path.join(tmpRoot, 'docs/planning/ACTIVE_PLAN.md');
    const serenaPath = path.join(tmpRoot, '.serena/memories/active_chunk_context.md');
    const retiredCursorPath = path.join(tmpRoot, 'docs/archive/state/PC_ANTIGRAVITY_STATE.json');

    const ledger = JSON.parse(fs.readFileSync(ledgerPath, 'utf-8'));
    fs.mkdirSync(path.join(tmpRoot, ledger.completed_phases_summary.manifests_dir), { recursive: true });
    fs.mkdirSync(path.join(tmpRoot, ledger.completed_phases_summary.archived_state_dir), { recursive: true });
    for (const ms of ledger.milestones) {
      for (const relPath of ms.deliverable_paths) {
        const abs = path.join(tmpRoot, relPath);
        fs.mkdirSync(path.dirname(abs), { recursive: true });
        if (!fs.existsSync(abs)) fs.writeFileSync(abs, 'stub', 'utf-8');
      }
    }
    const sentinelCursor = '{"retired":true,"sentinel":"must-not-change"}\n';
    fs.writeFileSync(retiredCursorPath, sentinelCursor, 'utf-8');

    execSync('git init -b aios/v2-bootstrap', { cwd: tmpRoot, stdio: 'ignore' });
    execSync('git config user.email "test@aasha.local"', { cwd: tmpRoot, stdio: 'ignore' });
    execSync('git config user.name "AASHA Test"', { cwd: tmpRoot, stdio: 'ignore' });
    execSync('git add package.json', { cwd: tmpRoot, stdio: 'ignore' });
    execSync('git commit -m "init"', { cwd: tmpRoot, stdio: 'ignore' });

    const syncRes = runReconcile(tmpRoot, '--sync --json');
    assert.equal(syncRes.code, 0, syncRes.stdout);
    assert.equal(JSON.parse(syncRes.stdout).passed, true);
    assert.equal(fs.readFileSync(retiredCursorPath, 'utf-8'), sentinelCursor);

    const cleanLedger = fs.readFileSync(ledgerPath, 'utf-8');
    const cleanPlan = fs.readFileSync(planPath, 'utf-8');
    const cleanSerena = fs.readFileSync(serenaPath, 'utf-8');
    const restore = () => {
      fs.writeFileSync(ledgerPath, cleanLedger, 'utf-8');
      fs.writeFileSync(planPath, cleanPlan, 'utf-8');
      fs.writeFileSync(serenaPath, cleanSerena, 'utf-8');
    };

    // 1a. Missing deliverable path on disk
    const l1 = JSON.parse(cleanLedger);
    l1.milestones[0].deliverable_paths.push('missing/hallucinated_file.mjs');
    fs.writeFileSync(ledgerPath, JSON.stringify(l1, null, 2));
    let r = runReconcile(tmpRoot);
    assert.equal(r.code, 1);
    assert.match(JSON.parse(r.stdout).errors.join('\n'), /missing deliverable_path on disk/);
    restore();

    // 1b. Empty deliverable_paths[]
    const l1b = JSON.parse(cleanLedger);
    l1b.milestones[0].deliverable_paths = [];
    fs.writeFileSync(ledgerPath, JSON.stringify(l1b, null, 2));
    r = runReconcile(tmpRoot);
    assert.equal(r.code, 1);
    assert.match(JSON.parse(r.stdout).errors.join('\n'), /deliverable_paths\[\] must be non-empty/);
    restore();

    // 2a. Missing verification command script
    const l2 = JSON.parse(cleanLedger);
    l2.milestones[1].verification_commands.push('npm run missing:script');
    fs.writeFileSync(ledgerPath, JSON.stringify(l2, null, 2));
    r = runReconcile(tmpRoot);
    assert.equal(r.code, 1);
    assert.match(JSON.parse(r.stdout).errors.join('\n'), /missing script "missing:script"/);
    restore();

    // 2b. Empty verification_commands[]
    const l2b = JSON.parse(cleanLedger);
    l2b.milestones[1].verification_commands = [];
    fs.writeFileSync(ledgerPath, JSON.stringify(l2b, null, 2));
    r = runReconcile(tmpRoot);
    assert.equal(r.code, 1);
    assert.match(JSON.parse(r.stdout).errors.join('\n'), /verification_commands\[\] must be non-empty/);
    restore();

    // 3. ACTIVE_PLAN.md <-> PROGRESS_LEDGER.json status mismatch
    const tamperedPlan = cleanPlan.replace(
      /(\|\s*\*\*M2\*\*[^|\r\n]*\|[^|\r\n]*\|)\s*VERIFIED\s*\|/,
      '$1 IN_PROGRESS |'
    );
    assert.notEqual(tamperedPlan, cleanPlan, 'Tampered ACTIVE_PLAN.md must differ from clean plan');
    fs.writeFileSync(planPath, tamperedPlan, 'utf-8');
    r = runReconcile(tmpRoot);
    assert.equal(r.code, 1);
    assert.match(JSON.parse(r.stdout).errors.join('\n'), /ACTIVE_PLAN\.md parity mismatch for M2/);
    restore();

    // 4. .serena/memories/active_chunk_context.md mismatch
    fs.writeFileSync(
      serenaPath,
      '# Active AASHA V3 Unified IDE-Cloud Context (Auto-Synced)\n- **Lamport Epoch**: `198`\n',
      'utf-8'
    );
    r = runReconcile(tmpRoot);
    assert.equal(r.code, 1);
    assert.match(JSON.parse(r.stdout).errors.join('\n'), /active_chunk_context\.md mismatch/);
    restore();
  } finally {
    fs.rmSync(tmpRoot, { recursive: true, force: true });
  }
});

test('fastify_http_shim prioritizes static routes before parameterized routes and runs onClose hooks', async () => {
  const shimApp = ShimFastify();
  let closed = false;
  shimApp.addHook('onClose', async () => {
    closed = true;
  });
  // Register dynamic route BEFORE static route deliberately
  shimApp.get('/api/student/custom-pdf-mastery/:studentId', async (req) => ({
    route: 'param',
    studentId: req.params.studentId,
  }));
  shimApp.get('/api/student/custom-pdf-mastery/export-pack', async () => ({
    route: 'static-export-pack',
  }));

  const addr = await shimApp.listen({ port: 0, host: '127.0.0.1' });
  try {
    const staticRes = await fetch(`${addr}/api/student/custom-pdf-mastery/export-pack`);
    assert.equal(staticRes.status, 200);
    assert.deepEqual(await staticRes.json(), { route: 'static-export-pack' });

    const paramRes = await fetch(`${addr}/api/student/custom-pdf-mastery/stu-123`);
    assert.equal(paramRes.status, 200);
    assert.deepEqual(await paramRes.json(), { route: 'param', studentId: 'stu-123' });
  } finally {
    await shimApp.close();
  }
  assert.equal(closed, true);
});

test('server.js enforces 403 INVALID_STAFF_PIN on 3 Studio endpoints, routes static export-pack, isolates DBs, and releases handles on close', async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-srv-reg-'));
  const db1 = path.join(tmpDir, 's1.db');
  const db2 = path.join(tmpDir, 's2.db');
  const STAFF_PIN = process.env.AASHA_STAFF_PIN || '1080';

  const app1 = buildServer({ dbPath: db1 });
  const app2 = buildServer({ dbPath: db2 });
  const addr1 = await app1.listen({ port: 0, host: '127.0.0.1' });
  const addr2 = await app2.listen({ port: 0, host: '127.0.0.1' });

  try {
    const unauthCreate = await fetch(`${addr1}/api/studio/pdf-compile-job`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ pdfName: 'X.pdf', subject: 'science', grade: 4, board: 'NCERT' }),
    });
    assert.equal(unauthCreate.status, 403);
    assert.equal((await unauthCreate.json()).error, 'INVALID_STAFF_PIN');

    const okCreate = await fetch(`${addr1}/api/studio/pdf-compile-job`, {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'x-staff-pin': STAFF_PIN },
      body: JSON.stringify({
        jobId: 'REG-BOUNDARY-JOB',
        pdfName: 'Boundary.pdf',
        subject: 'science',
        grade: 4,
        board: 'NCERT',
      }),
    });
    assert.equal(okCreate.status, 200);

    const unauthExec = await fetch(`${addr1}/api/studio/pdf-compile-job/REG-BOUNDARY-JOB/execute`, {
      method: 'POST',
      headers: { 'x-staff-pin': '0000' },
    });
    assert.equal(unauthExec.status, 403);
    assert.equal((await unauthExec.json()).error, 'INVALID_STAFF_PIN');

    const unauthHtml = await fetch(`${addr1}/api/studio/pdf-compile-job/REG-BOUNDARY-JOB/html?staffPin=0000`);
    assert.equal(unauthHtml.status, 403);
    assert.equal((await unauthHtml.json()).error, 'INVALID_STAFF_PIN');

    const exportRes = await fetch(`${addr1}/api/student/custom-pdf-mastery/export-pack?centerId=REG-C1`);
    assert.equal(exportRes.status, 200);
    const exportJson = await exportRes.json();
    assert.equal(exportJson.schema_version, 'aasha.custom_pdf_mastery.pack.v1');
    assert.equal(exportJson.studentId, undefined);

    const jobs1 = await (await fetch(`${addr1}/api/studio/pdf-compile-jobs`)).json();
    const jobs2 = await (await fetch(`${addr2}/api/studio/pdf-compile-jobs`)).json();
    assert.equal(jobs1.jobs.some((j) => j.jobId === 'REG-BOUNDARY-JOB'), true);
    assert.equal(jobs2.jobs.some((j) => j.jobId === 'REG-BOUNDARY-JOB'), false);
  } finally {
    await app1.close();
    await app2.close();
    fs.rmSync(tmpDir, { recursive: true, force: true });
    assert.equal(fs.existsSync(tmpDir), false);
  }
});
