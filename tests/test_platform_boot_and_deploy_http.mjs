import assert from 'node:assert/strict';
import fs from 'node:fs';
import net from 'node:net';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

function getFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.unref();
    srv.on('error', reject);
    srv.listen(0, '127.0.0.1', () => {
      const { port } = srv.address();
      srv.close(() => resolve(port));
    });
  });
}

async function waitForServerReady(baseUrl, child, timeoutMs = 10000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (child.exitCode !== null) {
      throw new Error(`Server exited prematurely with code ${child.exitCode}`);
    }
    try {
      const res = await fetch(`${baseUrl}/api/health`);
      if (res.ok) return;
    } catch (_e) {
      // retry
    }
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error('Timed out waiting for Aasha-AI/server/server.js to listen');
}

async function main() {
  const port = await getFreePort();
  const baseUrl = `http://127.0.0.1:${port}`;
  const verifiedDir = path.join(repoRoot, 'dist', 'verified_offline_modules');
  fs.mkdirSync(verifiedDir, { recursive: true });
  const tempModuleName = `_smoke_test_platform_${process.pid}.html`;
  const tempModulePath = path.join(verifiedDir, tempModuleName);
  fs.writeFileSync(tempModulePath, '<!doctype html><html><body>AASHA Platform Smoke</body></html>', 'utf-8');

  const child = spawn(process.execPath, ['Aasha-AI/server/server.js'], {
    cwd: repoRoot,
    env: { ...process.env, PORT: String(port), HOST: '127.0.0.1' },
    stdio: ['ignore', 'pipe', 'pipe'],
  });

  let stderr = '';
  child.stderr.on('data', (chunk) => { stderr += chunk.toString(); });

  try {
    await waitForServerReady(baseUrl, child);

    // 1. Health endpoint
    const healthRes = await fetch(`${baseUrl}/api/health`);
    assert.equal(healthRes.status, 200);
    const healthJson = await healthRes.json();
    assert.equal(healthJson.status, 'ok');
    assert.equal(healthJson.service, 'aasha-centre-server');

    // 2. Student PWA root, manifest, service worker & modular feature JS
    const rootRes = await fetch(`${baseUrl}/`);
    assert.equal(rootRes.status, 200);
    assert.match(rootRes.headers.get('content-type') || '', /text\/html/);
    const rootHtml = await rootRes.text();
    assert.ok(rootHtml.length > 500, 'PWA index.html should be non-empty');

    const swRes = await fetch(`${baseUrl}/sw.js`);
    assert.equal(swRes.status, 200);
    assert.match(swRes.headers.get('content-type') || '', /javascript/);

    const featureRes = await fetch(`${baseUrl}/src/features/peer_voice_qr.js`);
    assert.equal(featureRes.status, 200);
    const featureJs = await featureRes.text();
    assert.ok(featureJs.includes('parseParentVoiceQrPayload'));

    // 3. Path traversal protection on static routes
    const traversalRes = await fetch(`${baseUrl}/src/../../package.json`);
    assert.ok([400, 403, 404].includes(traversalRes.status), `Expected 4xx on traversal, got ${traversalRes.status}`);

    // 4. Verified offline modules listing + launch + traversal guard
    const listRes = await fetch(`${baseUrl}/api/verified-modules`);
    assert.equal(listRes.status, 200);
    const listJson = await listRes.json();
    assert.equal(listJson.status, 'ok');
    assert.ok(listJson.verified_modules.some((m) => m.filename === tempModuleName));

    const modRes = await fetch(`${baseUrl}/verified-modules/${tempModuleName}`);
    assert.equal(modRes.status, 200);
    const modHtml = await modRes.text();
    assert.ok(modHtml.includes('AASHA Platform Smoke'));

    const badModRes = await fetch(`${baseUrl}/verified-modules/..%2Fpackage.json`);
    assert.equal(badModRes.status, 400);

    // 5. 3-plane status endpoint
    const statusRes = await fetch(`${baseUrl}/api/platform/3plane-status`);
    assert.equal(statusRes.status, 200);
    const statusJson = await statusRes.json();
    assert.equal(statusJson.status, 'ok');
    assert.equal(typeof statusJson.live_counts.verified_offline_modules, 'number');


    // 6. HITL promotion security gate & promotion flow
    const hitlDir = path.join(repoRoot, 'HITL_REVIEW_QUEUE');
    const badHitlName = `_smoke_bad_${process.pid}.html`;
    const badHitlPath = path.join(hitlDir, badHitlName);
    const goodHitlName = `_smoke_good_${process.pid}.html`;
    const goodHitlPath = path.join(hitlDir, goodHitlName);
    const promotedGoodPath = path.join(verifiedDir, goodHitlName);
    fs.writeFileSync(badHitlPath, '<html><script src="https://evil.example.com/x.js"></script></html>', 'utf-8');
    fs.writeFileSync(goodHitlPath, '<!doctype html><html xmlns="http://www.w3.org/1999/xhtml"><body>Clean Offline Module</body></html>', 'utf-8');
    try {
      const badPromRes = await fetch(`${baseUrl}/api/verified-modules/promote`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: badHitlName, action: 'promote' }),
      });
      assert.equal(badPromRes.status, 422);
      const badPromJson = await badPromRes.json();
      assert.equal(badPromJson.error, 'EXTERNAL_URL_DETECTED');

      const goodPromRes = await fetch(`${baseUrl}/api/verified-modules/promote`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: goodHitlName, action: 'promote' }),
      });
      assert.equal(goodPromRes.status, 200);
      const goodPromJson = await goodPromRes.json();
      assert.equal(goodPromJson.status, 'promoted');

      const launchedRes = await fetch(`${baseUrl}${goodPromJson.launch_url}`);
      assert.equal(launchedRes.status, 200);
    } finally {
      for (const f of [badHitlPath, goodHitlPath, promotedGoodPath]) {
        if (fs.existsSync(f)) fs.unlinkSync(f);
      }
    }


    // 7. Batch promote all 31+ certified NCERT HITL Arena modules
    const batchRes = await fetch(`${baseUrl}/api/verified-modules/promote-batch`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: '{}',
    });
    assert.equal(batchRes.status, 200);
    const batchJson = await batchRes.json();
    assert.ok((batchJson.promoted_count + batchJson.blocked_count) >= 31, `Expected >= 31 evaluated NCERT Arena modules, got ${batchJson.promoted_count + batchJson.blocked_count}`);
    assert.ok(batchJson.promoted_count >= 30, `Expected >= 30 promoted NCERT Arena modules, got ${batchJson.promoted_count}`);
    const nonGovernanceBlocks = (batchJson.blocked || []).filter((b) => b.reason !== 'TEACHER_APPROVAL_REQUIRED');
    assert.equal(nonGovernanceBlocks.length, 0, 'All certified HITL Arena modules must pass xhtml xmlns & 20 MiB gates');


    // 8. 3-Plane job enqueue endpoint (validation + colab_queue write + cleanup)
    const badEnqRes = await fetch(`${baseUrl}/api/platform/enqueue-job`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target: 'invalid', topic: 'Friction' }),
    });
    assert.equal(badEnqRes.status, 400);

    const enqRes = await fetch(`${baseUrl}/api/platform/enqueue-job`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target: 'colab', topic: 'Smoke Friction Class 8', grade: 8 }),
    });
    assert.equal(enqRes.status, 201);
    const enqJson = await enqRes.json();
    assert.equal(enqJson.status, 'queued');
    const enqFilePath = path.join(repoRoot, 'colab_queue', enqJson.queue_file);
    try {
      assert.ok(fs.existsSync(enqFilePath), 'Queued job JSON must exist in colab_queue/');
      const postEnqStatus = await fetch(`${baseUrl}/api/platform/3plane-status`);
      const postEnqJson = await postEnqStatus.json();
      assert.ok(postEnqJson.live_counts.colab_queue >= 1);
    } finally {
      if (fs.existsSync(enqFilePath)) fs.unlinkSync(enqFilePath);
    }


    // 9. Gurukul SQLite curriculum stats & items endpoints
    const gStatsRes = await fetch(`${baseUrl}/api/gurukul/stats`);
    assert.equal(gStatsRes.status, 200);
    const gStatsJson = await gStatsRes.json();
    assert.ok(['ok', 'empty'].includes(gStatsJson.status));
    assert.equal(typeof gStatsJson.total_items, 'number');

    const gItemsRes = await fetch(`${baseUrl}/api/gurukul/items?limit=5`);
    assert.equal(gItemsRes.status, 200);
    const gItemsJson = await gItemsRes.json();
    assert.ok(Array.isArray(gItemsJson.items));

    // 10. 3-Plane jobs listing & Colab queue runner endpoints
    const jobsRes = await fetch(`${baseUrl}/api/platform/jobs`);
    assert.equal(jobsRes.status, 200);
    const jobsJson = await jobsRes.json();
    assert.equal(jobsJson.status, 'ok');
    assert.ok(Array.isArray(jobsJson.jobs));

    const procRes = await fetch(`${baseUrl}/api/platform/process-colab-queue`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: '{}',
    });
    assert.equal(procRes.status, 200);
    const procJson = await procRes.json();
    assert.equal(procJson.status, 'ok');
    assert.equal(typeof procJson.processed_count, 'number');

    console.log('✅ Live Platform Boot, PWA Static, Verified Modules, HITL Promote, 3-Plane & Gurukul HTTP Test PASSED (23/23)');
  } finally {
    child.kill('SIGTERM');
    await new Promise((resolve) => child.once('exit', resolve));
    if (fs.existsSync(tempModulePath)) {
      fs.unlinkSync(tempModulePath);
    }
    if (stderr.trim()) {
      console.error('[SERVER STDERR]', stderr.trim());
    }
  }
}

main().catch((err) => {
  console.error('❌ Platform boot & deploy HTTP test failed:', err);
  process.exit(1);
});
