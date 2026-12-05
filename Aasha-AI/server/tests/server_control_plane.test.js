const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');

const { fastify } = require('../server.js');

const WORK_ROOT = path.resolve(__dirname, '../../aasha-pipeline-with-master-json/work');
<<<<<<< HEAD
const JOBS_ROOT = path.join(WORK_ROOT, 'jobs');

test('Control Plane: GET /api/jobs lists existing jobs', async () => {
  const nestedJobId = `test_nested_list_${Date.now()}`;
  const nestedJobDir = path.join(JOBS_ROOT, nestedJobId);
  fs.mkdirSync(nestedJobDir, { recursive: true });
  fs.writeFileSync(path.join(nestedJobDir, 'job.json'), JSON.stringify({ id: nestedJobId, status: 'pending' }));

  try {
    const response = await fastify.inject({
      method: 'GET',
      url: '/api/jobs'
    });

    assert.equal(response.statusCode, 200);
    const data = JSON.parse(response.body);
    assert.equal(data.success, true);
    assert.ok(Array.isArray(data.jobs));
    assert.ok(data.count >= 1, 'Expected at least one job from work/jobs directory');
    assert.ok(!data.jobs.some((job) => job.id === 'jobs'), 'Container directory "jobs" must not be listed as a job');
  } finally {
    fs.rmSync(nestedJobDir, { recursive: true, force: true });
  }
});

test('Control Plane: GET /api/jobs paginates and validates query parameters', async () => {
  const firstPage = await fastify.inject({ method: 'GET', url: '/api/jobs?limit=2&offset=0' });
  assert.equal(firstPage.statusCode, 200);
  const firstData = JSON.parse(firstPage.body);
  assert.equal(firstData.limit, 2);
  assert.equal(firstData.offset, 0);
  assert.ok(firstData.jobs.length <= 2);
  assert.equal(firstData.count >= firstData.jobs.length, true);

  const secondPage = await fastify.inject({ method: 'GET', url: '/api/jobs?limit=2&offset=2' });
  assert.equal(secondPage.statusCode, 200);
  const secondData = JSON.parse(secondPage.body);
  assert.equal(secondData.limit, 2);
  assert.equal(secondData.offset, 2);
  if (firstData.jobs.length === 2 && secondData.jobs.length > 0) {
    assert.notEqual(firstData.jobs[0].id, secondData.jobs[0].id);
  }

  const invalidLimit = await fastify.inject({ method: 'GET', url: '/api/jobs?limit=0' });
  assert.equal(invalidLimit.statusCode, 400);
  const excessiveLimit = await fastify.inject({ method: 'GET', url: '/api/jobs?limit=201' });
  assert.equal(excessiveLimit.statusCode, 400);
});

test('Control Plane: GET /api/jobs filters date ranges and returns status counts', async () => {
  const baseId = `test_date_filter_${Date.now()}`;
  const fixtures = [
    { id: `${baseId}_a`, status: 'completed', created_at: '2026-01-10T00:00:00.000Z', updated_at: '2026-01-11T00:00:00.000Z' },
    { id: `${baseId}_b`, status: 'failed', created_at: '2026-01-20T00:00:00.000Z', updated_at: '2026-01-21T00:00:00.000Z' }
  ];
  for (const fixture of fixtures) {
    const directory = path.join(WORK_ROOT, fixture.id);
    fs.mkdirSync(directory, { recursive: true });
    fs.writeFileSync(path.join(directory, 'job.json'), JSON.stringify(fixture));
  }

  try {
    const createdRange = await fastify.inject({
      method: 'GET',
      url: '/api/jobs?created_after=2026-01-09T00%3A00%3A00Z&created_before=2026-01-15T00%3A00%3A00Z'
    });
    assert.equal(createdRange.statusCode, 200);
    const createdData = JSON.parse(createdRange.body);
    assert.ok(createdData.jobs.some((job) => job.id === fixtures[0].id));
    assert.ok(!createdData.jobs.some((job) => job.id === fixtures[1].id));
    assert.ok(createdData.status_counts.completed >= 1);
    assert.ok(createdData.status_counts.failed >= 1);

    const updatedRange = await fastify.inject({
      method: 'GET',
      url: '/api/jobs?updated_after=2026-01-20T00%3A00%3A00Z&updated_before=2026-01-22T00%3A00%3A00Z'
    });
    assert.equal(updatedRange.statusCode, 200);
    assert.ok(JSON.parse(updatedRange.body).jobs.some((job) => job.id === fixtures[1].id));

    const invalidDate = await fastify.inject({ method: 'GET', url: '/api/jobs?created_after=not-a-date' });
    assert.equal(invalidDate.statusCode, 400);
    const invertedRange = await fastify.inject({
      method: 'GET', url: '/api/jobs?created_after=2026-02-01&created_before=2026-01-01'
    });
    assert.equal(invertedRange.statusCode, 400);
  } finally {
    for (const fixture of fixtures) fs.rmSync(path.join(WORK_ROOT, fixture.id), { recursive: true, force: true });
  }
});

test('Control Plane: GET /api/jobs filters by status and supports maximum page size', async () => {
  const fixtureIds = Array.from({ length: 205 }, (_, index) => `test_max_page_${Date.now()}_${String(index).padStart(3, '0')}`);
  for (const fixtureId of fixtureIds) {
    const fixtureDir = path.join(WORK_ROOT, fixtureId);
    fs.mkdirSync(fixtureDir, { recursive: true });
    fs.writeFileSync(path.join(fixtureDir, 'job.json'), JSON.stringify({ id: fixtureId, status: 'running' }));
  }
  const runningJob = path.join(WORK_ROOT, `test_running_status_${Date.now()}`);
  fs.mkdirSync(runningJob, { recursive: true });
  fs.writeFileSync(path.join(runningJob, 'job.json'), JSON.stringify({ status: 'running' }));
  const completedJob = path.join(WORK_ROOT, `test_completed_status_${Date.now()}`);
  fs.mkdirSync(completedJob, { recursive: true });
  fs.writeFileSync(path.join(completedJob, 'job.json'), JSON.stringify({ status: 'completed' }));

  try {
    const filtered = await fastify.inject({ method: 'GET', url: '/api/jobs?status=RUNNING&limit=200' });
    assert.equal(filtered.statusCode, 200);
    const filteredData = JSON.parse(filtered.body);
    assert.equal(filteredData.status, 'running');
    assert.ok(filteredData.status_counts.running >= 206);
    assert.ok(filteredData.status_counts.completed > 0);
    assert.ok(filteredData.count >= 206);
    assert.ok(filteredData.jobs.every((job) => job.status === 'running'));
    assert.equal(filteredData.jobs.length, 200);

    const maxPage = await fastify.inject({ method: 'GET', url: '/api/jobs?limit=200' });
    assert.equal(maxPage.statusCode, 200);
    const maxPageData = JSON.parse(maxPage.body);
    assert.equal(maxPageData.limit, 200);
    assert.equal(maxPageData.jobs.length, 200);

    const invalidStatus = await fastify.inject({ method: 'GET', url: '/api/jobs?status=running%20now' });
    assert.equal(invalidStatus.statusCode, 400);
  } finally {
    for (const fixtureId of fixtureIds) {
      fs.rmSync(path.join(WORK_ROOT, fixtureId), { recursive: true, force: true });
    }
    fs.rmSync(runningJob, { recursive: true, force: true });
    fs.rmSync(completedJob, { recursive: true, force: true });
  }
});

test('Control Plane: job routes reject invalid job IDs', async () => {
  const traversal = await fastify.inject({
    method: 'POST', url: '/api/jobs/%2e%2e%2fescape/control',
    payload: { action: 'pause' }
  });
  assert.equal(traversal.statusCode, 400);

  const malformed = await fastify.inject({ method: 'GET', url: '/api/jobs/%2F/quarantine' });
  assert.equal(malformed.statusCode, 400);
=======

test('Control Plane: GET /api/jobs lists existing jobs', async () => {
  const response = await fastify.inject({
    method: 'GET',
    url: '/api/jobs'
  });

  assert.equal(response.statusCode, 200);
  const data = JSON.parse(response.body);
  assert.equal(data.success, true);
  assert.ok(Array.isArray(data.jobs));
  assert.ok(data.count >= 1, 'Expected at least one job from work/jobs directory');
>>>>>>> b52c04a4979892cb470a21226c13a45389117b61
});

test('Control Plane: POST /api/jobs/:id/control validates actions and writes signal', async () => {
  const testJobId = `test_job_ctrl_${Date.now()}`;
  const testWorkDir = path.join(WORK_ROOT, testJobId);
  fs.mkdirSync(testWorkDir, { recursive: true });

  // 1. Invalid action rejection
  const invalidRes = await fastify.inject({
    method: 'POST',
    url: `/api/jobs/${testJobId}/control`,
    headers: { 'content-type': 'application/json' },
    payload: { action: 'explode' }
  });
  assert.equal(invalidRes.statusCode, 400);

  // 2. Dispatch 'pause' action
  const pauseRes = await fastify.inject({
    method: 'POST',
    url: `/api/jobs/${testJobId}/control`,
    headers: { 'content-type': 'application/json' },
    payload: { action: 'pause', issuer: 'unit_test', reason: 'Testing pause' }
  });
  assert.equal(pauseRes.statusCode, 200);
  const pauseData = JSON.parse(pauseRes.body);
  assert.equal(pauseData.success, true);
  assert.equal(pauseData.action, 'pause');

  const controlFile = path.join(testWorkDir, 'control.json');
  assert.ok(fs.existsSync(controlFile));
  const writtenControl = JSON.parse(fs.readFileSync(controlFile, 'utf-8'));
  assert.equal(writtenControl.action, 'pause');
  assert.equal(writtenControl.status, 'pending');

  // 3. Dispatch 'approve_intervention'
  const approveRes = await fastify.inject({
    method: 'POST',
    url: `/api/jobs/${testJobId}/control`,
    headers: { 'content-type': 'application/json' },
    payload: { action: 'approve_intervention', issuer: 'super_admin', reason: 'Reviewed and certified' }
  });
  assert.equal(approveRes.statusCode, 200);

  const approvalFile = path.join(testWorkDir, 'intervention_approval.json');
  assert.ok(fs.existsSync(approvalFile));
  const writtenApproval = JSON.parse(fs.readFileSync(approvalFile, 'utf-8'));
  assert.equal(writtenApproval.approved, true);
  assert.equal(writtenApproval.approved_by, 'super_admin');

  // Verify evidence ledger updated
  const evidenceRes = await fastify.inject({
    method: 'GET',
    url: `/api/evidence/hil_override_${testJobId}`
  });
  assert.equal(evidenceRes.statusCode, 200);
  const evidenceData = JSON.parse(evidenceRes.body);
  assert.equal(evidenceData.entry.final_status, 'VERIFIED');

  // Cleanup test folder
  fs.rmSync(testWorkDir, { recursive: true, force: true });
});

test('Control Plane: GET /api/jobs/:id/quarantine returns packet if present', async () => {
  const testJobId = `test_job_quarantine_${Date.now()}`;
  const testWorkDir = path.join(WORK_ROOT, testJobId);
  fs.mkdirSync(testWorkDir, { recursive: true });

  // Not quarantined yet -> 404
  const res404 = await fastify.inject({
    method: 'GET',
    url: `/api/jobs/${testJobId}/quarantine`
  });
  assert.equal(res404.statusCode, 404);

  // Write quarantine packet
  const packet = {
    quarantined: true,
    role: 'QAAgent',
    violations: [{ check: 'no_spoilers', reason: 'Answer revealed in hint' }]
  };
  fs.writeFileSync(path.join(testWorkDir, 'quarantine_packet.json'), JSON.stringify(packet, null, 2), 'utf-8');

  // Now it returns 200
  const res200 = await fastify.inject({
    method: 'GET',
    url: `/api/jobs/${testJobId}/quarantine`
  });
  assert.equal(res200.statusCode, 200);
  const data = JSON.parse(res200.body);
  assert.equal(data.success, true);
  assert.equal(data.quarantine_packet.violations[0].check, 'no_spoilers');

  // Cleanup
  fs.rmSync(testWorkDir, { recursive: true, force: true });
});
<<<<<<< HEAD

test('Control Plane: nested work/jobs/<id> supports control and quarantine and excludes jobs container', async () => {
  const nestedJobId = `000_test_nested_job_${Date.now()}`;
  const nestedJobDir = path.join(JOBS_ROOT, nestedJobId);
  fs.mkdirSync(nestedJobDir, { recursive: true });
  fs.writeFileSync(path.join(nestedJobDir, 'job.json'), JSON.stringify({ id: nestedJobId, status: 'running' }));
  fs.writeFileSync(path.join(nestedJobDir, 'quarantine_packet.json'), JSON.stringify({
    quarantined: true,
    role: 'QAAgent',
    violations: [{ check: 'nested_check', reason: 'Nested job quarantine verification' }]
  }));

  try {
    const listRes = await fastify.inject({ method: 'GET', url: '/api/jobs?limit=200' });
    assert.equal(listRes.statusCode, 200);
    const listData = JSON.parse(listRes.body);
    assert.ok(listData.jobs.some((job) => job.id === nestedJobId));
    assert.ok(!listData.jobs.some((job) => job.id === 'jobs'));

    const ctrlRes = await fastify.inject({
      method: 'POST',
      url: `/api/jobs/${nestedJobId}/control`,
      headers: { 'content-type': 'application/json' },
      payload: { action: 'pause', issuer: 'unit_test', reason: 'Nested pause test' }
    });
    assert.equal(ctrlRes.statusCode, 200);
    assert.ok(fs.existsSync(path.join(nestedJobDir, 'control.json')));

    const quarantineRes = await fastify.inject({
      method: 'GET',
      url: `/api/jobs/${nestedJobId}/quarantine`
    });
    assert.equal(quarantineRes.statusCode, 200);
    const quarantineData = JSON.parse(quarantineRes.body);
    assert.equal(quarantineData.quarantine_packet.violations[0].check, 'nested_check');
  } finally {
    fs.rmSync(nestedJobDir, { recursive: true, force: true });
  }
});
=======
>>>>>>> b52c04a4979892cb470a21226c13a45389117b61
