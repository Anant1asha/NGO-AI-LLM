const fastify = require('fastify')({ logger: true });
const cors = require('@fastify/cors');
const { request } = require('undici'); 
const sqlite3 = require('sqlite3').verbose();
const path = require('path');
const fs = require('fs');

// Initialize database for syncing. DB_PATH can point to a persistent mounted volume.
const dbPath = path.resolve(process.env.DB_PATH || path.join(__dirname, 'offline_sync.db'));
require('fs').mkdirSync(path.dirname(dbPath), { recursive: true });
const db = new sqlite3.Database(dbPath);

fastify.register(cors, { origin: '*' });

fastify.get('/healthz', async () => ({ status: 'ok' }));

// Resolve the workspace root from this server directory; job control files live under work/.
const WORK_ROOT = path.resolve(process.env.JOB_WORK_ROOT || path.resolve(__dirname, '../aasha-pipeline-with-master-json/work'));
const JOBS_ROOT = path.join(WORK_ROOT, 'jobs');
const JOB_ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;

function resolveJobDirectory(jobId) {
  if (!JOB_ID_PATTERN.test(jobId) || jobId === '.' || jobId === '..') return null;
  const nestedJobDirectory = path.resolve(JOBS_ROOT, jobId);
  if (
    nestedJobDirectory.startsWith(`${JOBS_ROOT}${path.sep}`) &&
    fs.existsSync(nestedJobDirectory) &&
    fs.statSync(nestedJobDirectory).isDirectory()
  ) {
    return nestedJobDirectory;
  }
  const jobDirectory = path.resolve(WORK_ROOT, jobId);
  return jobDirectory.startsWith(`${WORK_ROOT}${path.sep}`) ? jobDirectory : null;
}

function readJobMetadata(jobDirectory) {
  for (const filename of ['job.json', 'status.json']) {
    const metadataPath = path.join(jobDirectory, filename);
    if (!fs.existsSync(metadataPath)) continue;
    try {
      const metadata = JSON.parse(fs.readFileSync(metadataPath, 'utf8'));
      if (metadata && typeof metadata === 'object') return metadata;
    } catch {
      // Ignore malformed metadata and check the next known metadata file.
    }
  }
  return {};
}

function readJobStatus(jobDirectory, metadata = readJobMetadata(jobDirectory)) {
  if (typeof metadata.status === 'string' && metadata.status.trim()) return metadata.status.trim().toLowerCase();
  const controlPath = path.join(jobDirectory, 'control.json');
  if (fs.existsSync(controlPath)) {
    try {
      const control = JSON.parse(fs.readFileSync(controlPath, 'utf8'));
      if (typeof control.status === 'string' && control.status.trim()) return control.status.trim().toLowerCase();
    } catch {
      // A missing/invalid control status is reported as unknown.
    }
  }
  return 'unknown';
}

fastify.get('/api/jobs', async (req, reply) => {
  const {
    limit: rawLimit = '50', offset: rawOffset = '0', status: rawStatus,
    created_after: rawCreatedAfter, created_before: rawCreatedBefore,
    updated_after: rawUpdatedAfter, updated_before: rawUpdatedBefore
  } = req.query || {};
  if (!/^[1-9]\d*$/.test(String(rawLimit)) || !/^(0|[1-9]\d*)$/.test(String(rawOffset))) {
    return reply.code(400).send({ success: false, error: 'limit must be a positive integer and offset a non-negative integer' });
  }
  const limit = Number(rawLimit);
  const offset = Number(rawOffset);
  if (!Number.isSafeInteger(limit) || limit > 200 || !Number.isSafeInteger(offset)) {
    return reply.code(400).send({ success: false, error: 'limit must be between 1 and 200 and offset must be a safe integer' });
  }
  if (rawStatus !== undefined && (typeof rawStatus !== 'string' || !/^[a-zA-Z0-9_-]{1,40}$/.test(rawStatus))) {
    return reply.code(400).send({ success: false, error: 'status must be a 1-40 character alphanumeric value with optional underscores or hyphens' });
  }
  const status = rawStatus?.toLowerCase();
  const dateBounds = {};
  for (const [name, value] of Object.entries({
    created_after: rawCreatedAfter, created_before: rawCreatedBefore,
    updated_after: rawUpdatedAfter, updated_before: rawUpdatedBefore
  })) {
    if (value === undefined) continue;
    if (typeof value !== 'string' || Number.isNaN(Date.parse(value))) {
      return reply.code(400).send({ success: false, error: `${name} must be a valid ISO date or timestamp` });
    }
    dateBounds[name] = Date.parse(value);
  }
  if (dateBounds.created_after !== undefined && dateBounds.created_before !== undefined && dateBounds.created_after > dateBounds.created_before) {
    return reply.code(400).send({ success: false, error: 'created_after must be earlier than or equal to created_before' });
  }
  if (dateBounds.updated_after !== undefined && dateBounds.updated_before !== undefined && dateBounds.updated_after > dateBounds.updated_before) {
    return reply.code(400).send({ success: false, error: 'updated_after must be earlier than or equal to updated_before' });
  }

  try {
    const jobs = [];
    for (const root of [JOBS_ROOT, WORK_ROOT]) {
      if (!fs.existsSync(root)) continue;
      for (const entry of fs.readdirSync(root, { withFileTypes: true })) {
        if (root === WORK_ROOT && entry.name === 'jobs') continue;
        if (entry.isDirectory() && JOB_ID_PATTERN.test(entry.name)) {
          const jobDirectory = path.join(root, entry.name);
          const metadata = readJobMetadata(jobDirectory);
          jobs.push({
            id: entry.name,
            path: jobDirectory,
            status: readJobStatus(jobDirectory, metadata),
            ...(typeof metadata.created_at === 'string' ? { created_at: metadata.created_at } : {}),
            ...(typeof metadata.updated_at === 'string' ? { updated_at: metadata.updated_at } : {})
          });
        }
      }
    }
    const uniqueJobs = [...new Map(jobs.map((job) => [job.id, job])).values()]
      .sort((a, b) => a.id.localeCompare(b.id));
    const statusCounts = uniqueJobs.reduce((counts, job) => {
      counts[job.status] = (counts[job.status] || 0) + 1;
      return counts;
    }, {});
    const filteredJobs = uniqueJobs.filter((job) => {
      if (status && job.status !== status) return false;
      for (const [bound, timestamp] of Object.entries(dateBounds)) {
        const field = bound.startsWith('created_') ? 'created_at' : 'updated_at';
        const jobTimestamp = Date.parse(job[field]);
        if (!Number.isFinite(jobTimestamp)) return false;
        if (bound.endsWith('_after') && jobTimestamp < timestamp) return false;
        if (bound.endsWith('_before') && jobTimestamp > timestamp) return false;
      }
      return true;
    });
    const page = filteredJobs.slice(offset, offset + limit);
    return reply.send({
      success: true,
      count: filteredJobs.length,
      limit,
      offset,
      ...(status ? { status } : {}),
      status_counts: statusCounts,
      has_more: offset + page.length < filteredJobs.length,
      jobs: page
    });
  } catch (error) {
    fastify.log.error(error);
    return reply.code(500).send({ success: false, error: 'Unable to list jobs' });
  }
});

fastify.post('/api/jobs/:id/control', async (req, reply) => {
  const jobDirectory = resolveJobDirectory(req.params.id);
  if (!jobDirectory) return reply.code(400).send({ success: false, error: 'Invalid job id' });

  const { action, issuer = 'unknown', reason = '' } = req.body || {};
  const allowedActions = ['pause', 'resume', 'cancel', 'approve_intervention'];
  if (!allowedActions.includes(action)) {
    return reply.code(400).send({ success: false, error: `action must be one of: ${allowedActions.join(', ')}` });
  }
  if (!fs.existsSync(jobDirectory) || !fs.statSync(jobDirectory).isDirectory()) {
    return reply.code(404).send({ success: false, error: 'Job not found' });
  }

  try {
    const timestamp = new Date().toISOString();
    if (action === 'approve_intervention') {
      fs.writeFileSync(path.join(jobDirectory, 'intervention_approval.json'), JSON.stringify({
        approved: true,
        approved_by: issuer,
        reason,
        approved_at: timestamp
      }, null, 2), 'utf8');

      await new Promise((resolve, reject) => {
        db.run(
          `INSERT OR REPLACE INTO evidence_ledger
            (task_id, objective, repository_state, plan, agents_used, harness_used,
             tools_used, files_changed, tests_run, test_results, risks, decisions,
             rollback_plan, final_status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
          [`hil_override_${req.params.id}`, `Human intervention approved for ${req.params.id}`,
            JSON.stringify({ job_id: req.params.id }), 'Intervention approval recorded', '[]',
            issuer, '[]', JSON.stringify(['intervention_approval.json']), '[]',
            JSON.stringify({ approved: true }), '', reason, '', 'VERIFIED'],
          (error) => error ? reject(error) : resolve()
        );
      });
    } else {
      fs.writeFileSync(path.join(jobDirectory, 'control.json'), JSON.stringify({
        action,
        issuer,
        reason,
        status: 'pending',
        created_at: timestamp
      }, null, 2), 'utf8');
    }
    return reply.send({ success: true, job_id: req.params.id, action });
  } catch (error) {
    fastify.log.error(error);
    return reply.code(500).send({ success: false, error: 'Unable to write job control signal' });
  }
});

fastify.get('/api/jobs/:id/quarantine', async (req, reply) => {
  const jobDirectory = resolveJobDirectory(req.params.id);
  if (!jobDirectory) return reply.code(400).send({ success: false, error: 'Invalid job id' });
  const packetPath = path.join(jobDirectory, 'quarantine_packet.json');
  if (!fs.existsSync(packetPath)) return reply.code(404).send({ success: false, error: 'Quarantine packet not found' });
  try {
    const quarantinePacket = JSON.parse(fs.readFileSync(packetPath, 'utf8'));
    return reply.send({ success: true, quarantine_packet: quarantinePacket });
  } catch (error) {
    fastify.log.error(error);
    return reply.code(500).send({ success: false, error: 'Invalid quarantine packet' });
  }
});

// Setup database tables
db.serialize(() => {
  db.run(`CREATE TABLE IF NOT EXISTS student_sync_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT,
    chapter_id TEXT,
    payload TEXT,
    synced_at DATETIME DEFAULT CURRENT_TIMESTAMP
  )`);

  // AIOS V2: Evidence Ledger (SQLite Authoritative Local Storage — primary offline execution plane)
  db.run(`CREATE TABLE IF NOT EXISTS evidence_ledger (
    task_id        TEXT PRIMARY KEY,
    created_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    objective      TEXT NOT NULL,
    repository_state TEXT,
    plan           TEXT,
    agents_used    TEXT,
    harness_used   TEXT,
    tools_used     TEXT,
    files_changed  TEXT,
    tests_run      TEXT,
    test_results   TEXT,
    risks          TEXT,
    decisions      TEXT,
    rollback_plan  TEXT,
    final_status   TEXT NOT NULL DEFAULT 'PLANNED'
      CHECK(final_status IN ('PLANNED','RUNNING','BLOCKED','FAILED','VERIFIED','HIL_REQUIRED','COMPLETE'))
  )`);
});


/**
 * POST /api/sync
 * Receives batched scores and progress from tablets when they come online.
 */
fastify.post('/api/sync', async (req, reply) => {
  const body = (req.body && typeof req.body === 'object' && !Array.isArray(req.body)) ? req.body : {};
  const { student_id, chapter_id, payload } = body;
  if (!student_id || !chapter_id || payload === undefined) {
    return reply.code(400).send({ success: false, error: 'student_id, chapter_id, and payload are required' });
  }
  
  return new Promise((resolve) => {
    const stmt = db.prepare('INSERT INTO student_sync_data (student_id, chapter_id, payload) VALUES (?, ?, ?)');
    stmt.run(student_id, chapter_id, JSON.stringify(payload), function(err) {
      if (err) {
        fastify.log.error(err);
        return resolve(reply.code(500).send({ success: false, error: 'Database error' }));
      }
      resolve(reply.send({ success: true, message: 'Sync successful', recordId: this.lastID }));
    });
    stmt.finalize();
  });
});

/**
 * POST /api/generate/math
 * Routes math textbook parsing to NuminaMath-7B-TIR.
 */
fastify.post('/api/generate/math', async (req, reply) => {
  const body = (req.body && typeof req.body === 'object' && !Array.isArray(req.body)) ? req.body : {};
  const { text, learning_objective } = body;
  if (!text || !learning_objective) {
    return reply.code(400).send({ success: false, error: 'text and learning_objective are required' });
  }
  const numinaMathUrl = (process.env.NUMINAMATH_URL || 'http://localhost:8000').replace(/\/+$/, '');
  try {
    const response = await request(`${numinaMathUrl}/v1/completions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: 'NuminaMath-7B-TIR',
        prompt: `Parse this math problem and output PIE JSON config.\nText: ${text}\nObjective: ${learning_objective}`,
        max_tokens: 1024
      })
    });
    const data = await response.body.json();
    return { success: true, ai_output: data };
  } catch (error) {
    fastify.log.error(error);
    return reply.code(500).send({ success: false, error: 'NuminaMath API failed' });
  }
});

/**
 * POST /api/generate/humanities
 * Routes non-math subjects to OpenRouter (Claude/GPT) for H5P Gamified JSON generation.
 */
fastify.post('/api/generate/humanities', async (req, reply) => {
  const body = (req.body && typeof req.body === 'object' && !Array.isArray(req.body)) ? req.body : {};
  const { text, template_type } = body;
  if (!text || !template_type) {
    return reply.code(400).send({ success: false, error: 'text and template_type are required' });
  }
  const is9Router = (process.env.DEFAULT_LLM_PROVIDER || '9router') === '9router';
  const targetUrl = is9Router
    ? `${process.env.NINEROUTER_BASE_URL || 'http://localhost:20128/v1'}/chat/completions`
    : 'https://openrouter.ai/api/v1/chat/completions';
  const rawAuth = is9Router ? process.env.NINEROUTER_API_KEY : process.env.OPENROUTER_API_KEY;
  const authToken = (rawAuth && !rawAuth.includes('YOUR_') && !rawAuth.toLowerCase().includes('placeholder'))
    ? rawAuth.trim()
    : '';
  const targetModel = is9Router
    ? (process.env.NINEROUTER_DEFAULT_MODEL || 'claude-combo')
    : 'nvidia/nemotron-3.5-lightning:free';

  try {
    const response = await request(targetUrl, {
      method: 'POST',
      headers: { 
        'Content-Type': 'application/json',
        ...(authToken ? { 'Authorization': `Bearer ${authToken}` } : {})
      },
      body: JSON.stringify({
        model: targetModel,
        messages: [
          { role: 'system', content: `You are an AI generating gamified JSON for H5P. Template: ${template_type}.` },
          { role: 'user', content: `Extract entities from this textbook text and output JSON: ${text}` }
        ]
      })
    });
    const data = await response.body.json();
    return { success: true, ai_output: data };
  } catch (error) {
    fastify.log.error(error);
    return reply.code(500).send({ success: false, error: 'LLM Generation failed' });
  }
});

/**
 * POST /api/evidence
 * AIOS V2: Record an evidence ledger entry (SQLite fallback path).
 * Primary path: hatchable PostgreSQL via evidence_client.ts.
 */
fastify.post('/api/evidence', async (req, reply) => {
  const entry = (req.body && typeof req.body === 'object' && !Array.isArray(req.body)) ? req.body : {};
  if (!entry.task_id || !entry.objective || !entry.final_status) {
    return reply.code(400).send({ success: false, error: 'task_id, objective, final_status required' });
  }
  const validStatuses = ['PLANNED','RUNNING','BLOCKED','FAILED','VERIFIED','HIL_REQUIRED','COMPLETE'];
  if (!validStatuses.includes(entry.final_status)) {
    return reply.code(400).send({ success: false, error: `final_status must be one of: ${validStatuses.join(', ')}` });
  }
  return new Promise((resolve) => {
    db.run(
      `INSERT OR REPLACE INTO evidence_ledger
        (task_id, objective, repository_state, plan, agents_used, harness_used,
         tools_used, files_changed, tests_run, test_results, risks, decisions,
         rollback_plan, final_status)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      [
        entry.task_id, entry.objective,
        JSON.stringify(entry.repository_state ?? {}),
        entry.plan ?? '', JSON.stringify(entry.agents_used ?? []),
        entry.harness_used ?? 'antigravity',
        JSON.stringify(entry.tools_used ?? []),
        JSON.stringify(entry.files_changed ?? []),
        JSON.stringify(entry.tests_run ?? []),
        JSON.stringify(entry.test_results ?? {}),
        entry.risks ?? '', entry.decisions ?? '',
        entry.rollback_plan ?? '', entry.final_status,
      ],
      function(err) {
        if (err) {
          fastify.log.error(err);
          return resolve(reply.code(500).send({ success: false, error: 'DB error' }));
        }
        resolve(reply.send({ success: true, task_id: entry.task_id }));
      }
    );
  });
});

/**
 * GET /api/evidence/:task_id
 * Retrieve a specific evidence ledger entry.
 */
fastify.get('/api/evidence/:task_id', async (req, reply) => {
  const { task_id } = req.params;
  return new Promise((resolve) => {
    db.get('SELECT * FROM evidence_ledger WHERE task_id = ?', [task_id], (err, row) => {
      if (err) return resolve(reply.code(500).send({ success: false, error: 'DB error' }));
      if (!row) return resolve(reply.code(404).send({ success: false, error: 'Not found' }));
      resolve(reply.send({ success: true, entry: row }));
    });
  });
});

/**
 * GET /api/evidence
 * List evidence ledger entries (most recent first, limit 50).
 */
fastify.get('/api/evidence', async (req, reply) => {
  return new Promise((resolve) => {
    db.all(
      'SELECT task_id, objective, final_status, harness_used, created_at FROM evidence_ledger ORDER BY created_at DESC LIMIT 50',
      [],
      (err, rows) => {
        if (err) return resolve(reply.code(500).send({ success: false, error: 'DB error' }));
        resolve(reply.send({ success: true, count: rows.length, entries: rows }));
      }
    );
  });
});

const start = async () => {
  try {
    await fastify.listen({ port: Number(process.env.PORT || 3000), host: '0.0.0.0' });
    fastify.log.info(`Server listening on ${fastify.server.address().port}`);
  } catch (err) {
    fastify.log.error(err);
    process.exit(1);
  }
};

if (require.main === module) {
  start();
}

module.exports = { fastify, db };

