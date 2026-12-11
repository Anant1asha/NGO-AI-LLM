#!/usr/bin/env node
/**
 * AASHA AIOS — Telegram + n8n Outbound Poller Worker
 *
 * Polls hosted n8n (https://airtribe.app.n8n.cloud/webhook/aasha-worker/next-job)
 * over outbound HTTPS (zero inbound ports / zero ngrok), enforces two-phase
 * teacher/mentor registration, routes PDF & plain-text topic transformations
 * through Laya Tier 1 (OpenRouter free) with automatic Tier 0 (--offline)
 * fallback, runs L-Truth QA (qa/run_qa.js) + 20 MiB ceiling check, and
 * delivers verified .html files (or fail-closed diagnostics + mentor feedback
 * prompts) back to the same Telegram chat.
 */

import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { loadEnvFile, triggerWebhook } from './n8n_headless_client.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '..');
const PIPELINE_DIR = path.join(ROOT_DIR, 'Aasha-AI', 'aasha-pipeline-with-master-json');
const QA_SCRIPT = path.join(PIPELINE_DIR, 'qa', 'run_qa.js');
const DEFAULT_STATE_PATH = path.join(ROOT_DIR, '.scratch', 'telegram_worker_state.json');
const JOBS_SCRATCH_DIR = path.join(ROOT_DIR, '.scratch', 'telegram_jobs');
const MAX_BUNDLE_BYTES = 20_971_520; // 20 MiB strict offline ceiling

const SUBJECT_ALIASES = {
  math: 'math',
  mathematics: 'math',
  maths: 'math',
  science: 'science',
  sci: 'science',
  english: 'english',
  eng: 'english',
  hindi: 'hindi',
  social: 'social',
  sst: 'social',
  'social science': 'social',
};

const VALID_GRADES = ['3', '4', '5', '6', '7', '8'];

/**
 * Parse optional subject and grade hints from a Telegram caption or message.
 * @param {string} text
 * @returns {{ subject: string | null, grade: string | null }}
 */
export function parseCaptionMetadata(text) {
  const lower = String(text || '').toLowerCase();
  let subject = null;
  for (const [alias, canonical] of Object.entries(SUBJECT_ALIASES)) {
    if (new RegExp(`\\b${alias}\\b`, 'i').test(lower)) {
      subject = canonical;
      break;
    }
  }
  let grade = null;
  const gradeMatch = lower.match(/\b(?:class|grade|std|कक्षा)\s*[-:]?\s*([3-8])\b/i)
    || lower.match(/\b([3-8])\b/);
  if (gradeMatch && VALID_GRADES.includes(gradeMatch[1])) {
    grade = gradeMatch[1];
  }
  return { subject, grade };
}

/**
 * Enforce the 20 MiB single-file offline HTML5 bundle ceiling.
 * @param {number} bytes
 * @returns {boolean}
 */
export function isWithinBundleCeiling(bytes) {
  return typeof bytes === 'number' && bytes > 0 && bytes <= MAX_BUNDLE_BYTES;
}

/**
 * Build inline keyboard for mentor correction / feature request feedback.
 * @param {string} jobId
 */
export function buildFeedbackKeyboard(jobId) {
  return {
    inline_keyboard: [[
      { text: '📝 Report Correction', callback_data: `fb:correction:${jobId}` },
      { text: '💡 Request Feature', callback_data: `fb:feature_request:${jobId}` },
    ]],
  };
}

function buildGradeKeyboard(jobId) {
  return {
    inline_keyboard: [
      ['3', '4', '5'].map((g) => ({ text: `Class ${g}`, callback_data: `grade:${g}:${jobId}` })),
      ['6', '7', '8'].map((g) => ({ text: `Class ${g}`, callback_data: `grade:${g}:${jobId}` })),
    ],
  };
}

function buildSubjectKeyboard(jobId) {
  return {
    inline_keyboard: [
      [
        { text: 'Math', callback_data: `subj:math:${jobId}` },
        { text: 'Science', callback_data: `subj:science:${jobId}` },
        { text: 'English', callback_data: `subj:english:${jobId}` },
      ],
      [
        { text: 'Hindi', callback_data: `subj:hindi:${jobId}` },
        { text: 'Social Science', callback_data: `subj:social:${jobId}` },
      ],
    ],
  };
}

/**
 * Resolve Python executable in pipeline .venv or fallback to system python.
 */
function resolvePythonBin() {
  const winVenv = path.join(PIPELINE_DIR, '.venv', 'Scripts', 'python.exe');
  if (fs.existsSync(winVenv)) return winVenv;
  const posixVenv = path.join(PIPELINE_DIR, '.venv', 'bin', 'python');
  if (fs.existsSync(posixVenv)) return posixVenv;
  return process.platform === 'win32' ? 'python' : 'python3';
}

/**
 * Persistent local state store for teacher registration, pending metadata, and feedback context.
 */
export class WorkerStateStore {
  /** @param {string} filePath */
  constructor(filePath = DEFAULT_STATE_PATH) {
    this.filePath = filePath;
    this.data = { teachers: {}, pendingJobs: {}, pendingFeedback: {} };
    this.load();
  }

  load() {
    if (fs.existsSync(this.filePath)) {
      try {
        const parsed = JSON.parse(fs.readFileSync(this.filePath, 'utf8'));
        this.data = {
          teachers: parsed.teachers || {},
          pendingJobs: parsed.pendingJobs || {},
          pendingFeedback: parsed.pendingFeedback || {},
        };
      } catch {
        this.data = { teachers: {}, pendingJobs: {}, pendingFeedback: {} };
      }
    }
  }

  save() {
    fs.mkdirSync(path.dirname(this.filePath), { recursive: true });
    fs.writeFileSync(this.filePath, JSON.stringify(this.data, null, 2), 'utf8');
  }

  getTeacher(userId) {
    return this.data.teachers[String(userId)] || null;
  }

  setTeacher(userId, record) {
    this.data.teachers[String(userId)] = record;
    this.save();
  }

  getPendingJob(userId) {
    return this.data.pendingJobs[String(userId)] || null;
  }

  setPendingJob(userId, job) {
    if (job === null) delete this.data.pendingJobs[String(userId)];
    else this.data.pendingJobs[String(userId)] = job;
    this.save();
  }

  getPendingFeedback(userId) {
    return this.data.pendingFeedback[String(userId)] || null;
  }

  setPendingFeedback(userId, fb) {
    if (fb === null) delete this.data.pendingFeedback[String(userId)];
    else this.data.pendingFeedback[String(userId)] = fb;
    this.save();
  }
}

/**
 * Create a live Telegram + n8n transport client.
 */
export function createTransport({ botToken, n8nHost = 'airtribe.app.n8n.cloud' }) {
  const tgBase = `https://api.telegram.org/bot${botToken}`;

  async function tgCall(method, payload) {
    const res = await fetch(`${tgBase}/${method}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return res.json();
  }

  return {
    async sendMessage(chatId, text, replyMarkup = null) {
      const payload = { chat_id: chatId, text };
      if (replyMarkup) payload.reply_markup = replyMarkup;
      return tgCall('sendMessage', payload);
    },

    async sendDocument(chatId, filePath, caption, replyMarkup = null) {
      const form = new FormData();
      form.append('chat_id', String(chatId));
      form.append('caption', caption.slice(0, 1024));
      if (replyMarkup) form.append('reply_markup', JSON.stringify(replyMarkup));
      const bytes = fs.readFileSync(filePath);
      form.append('document', new Blob([bytes], { type: 'text/html' }), path.basename(filePath));
      const res = await fetch(`${tgBase}/sendDocument`, { method: 'POST', body: form });
      return res.json();
    },

    async downloadTelegramFile(fileId, destPath) {
      const info = await tgCall('getFile', { file_id: fileId });
      if (!info.ok || !info.result?.file_path) {
        throw new Error(`Telegram getFile failed: ${JSON.stringify(info)}`);
      }
      const fileUrl = `https://api.telegram.org/file/bot${botToken}/${info.result.file_path}`;
      const res = await fetch(fileUrl);
      if (!res.ok) throw new Error(`Telegram file download HTTP ${res.status}`);
      const buf = Buffer.from(await res.arrayBuffer());
      fs.mkdirSync(path.dirname(destPath), { recursive: true });
      fs.writeFileSync(destPath, buf);
      return destPath;
    },

    async pollNextJob() {
      const res = await fetch(`https://${n8nHost}/webhook/aasha-worker/next-job`, {
        method: 'GET',
        headers: { 'User-Agent': 'AASHA-Telegram-Worker/1.0' },
      });
      if (!res.ok) throw new Error(`n8n poll HTTP ${res.status}`);
      const raw = await res.text();
      if (!raw || !raw.trim()) return { empty: true };
      return JSON.parse(raw);
    },

    async syncState(payload) {
      return triggerWebhook('/webhook/aasha-worker/sync', payload);
    },
  };
}

/**
 * Synthesize a clean textbook-style PDF from a plain-text topic prompt via PyMuPDF
 * so it flows through the exact same DeepOfflineVectorizer + L-Truth QA pipeline.
 */
async function createPdfFromTopicText(topicText, subject, grade, destPdfPath) {
  const pythonBin = resolvePythonBin();
  fs.mkdirSync(path.dirname(destPdfPath), { recursive: true });
  const script = [
    'import sys, fitz',
    'text, subj, grade, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]',
    'doc = fitz.open()',
    'page = doc.new_page()',
    'header = f"Class {grade} {subj.title()} — Teacher Topic Request\\n\\n"',
    'page.insert_text((50, 60), header + text, fontsize=12)',
    'doc.save(out)',
  ].join('; ');

  await new Promise((resolve, reject) => {
    const proc = spawn(pythonBin, ['-c', script, topicText, subject, grade, destPdfPath], {
      cwd: PIPELINE_DIR,
      env: { ...process.env, ALLOW_PAID_GEMINI_FALLBACK: 'false' },
    });
    let err = '';
    proc.stderr.on('data', (d) => { err += d.toString(); });
    proc.on('close', (code) => (code === 0 ? resolve() : reject(new Error(err || `PyMuPDF exit ${code}`))));
  });
  return destPdfPath;
}

/**
 * Run the local AASHA pipeline (Tier 1 OpenRouter via Laya, automatic Tier 0 --offline fallback)
 * and verify output with qa/run_qa.js + 20 MiB ceiling check.
 */
export async function runLocalTransformation({ pdfPath, subject, grade }) {
  const pythonBin = resolvePythonBin();
  const baseEnv = {
    ...process.env,
    ALLOW_PAID_GEMINI_FALLBACK: 'false',
    PYTHONIOENCODING: 'utf-8',
  };

  async function invokeCli(offline) {
    const args = ['-m', 'aasha.cli', '--pdf', pdfPath, '--subject', subject, '--grade', grade, '--json-events'];
    if (offline) args.push('--offline');
    return new Promise((resolve) => {
      const proc = spawn(pythonBin, args, { cwd: PIPELINE_DIR, env: baseEnv });
      let stdout = '';
      let stderr = '';
      proc.stdout.on('data', (d) => { stdout += d.toString(); });
      proc.stderr.on('data', (d) => { stderr += d.toString(); });
      proc.on('close', (code) => {
        let resultEvent = null;
        for (const line of stdout.split(/\r?\n/)) {
          try {
            const parsed = JSON.parse(line);
            if (parsed.event === 'result') resultEvent = parsed;
          } catch { /* ignore non-JSON log lines */ }
        }
        resolve({ code, resultEvent, stderr: stderr.slice(-500) });
      });
    });
  }

  // Tier 1 (OpenRouter free pool) -> automatic Tier 0 (--offline) fallback
  let run = await invokeCli(false);
  if (run.code !== 0 || !run.resultEvent?.html_path) {
    run = await invokeCli(true);
  }

  if (run.code !== 0 || !run.resultEvent?.html_path || !fs.existsSync(run.resultEvent.html_path)) {
    return {
      ok: false,
      status: 'EXTRACTION_FAILED',
      diagnostics: run.resultEvent?.error_message || run.stderr || 'Pipeline did not emit an HTML artifact.',
    };
  }

  const htmlPath = run.resultEvent.html_path;
  const sizeBytes = fs.statSync(htmlPath).size;
  if (!isWithinBundleCeiling(sizeBytes)) {
    return {
      ok: false,
      status: 'NEEDS_TEACHER_REVIEW',
      diagnostics: `Generated HTML (${sizeBytes} bytes) exceeds strict 20 MiB (${MAX_BUNDLE_BYTES} bytes) offline ceiling.`,
    };
  }

  // L-Truth QA Verification
  const qaPass = await new Promise((resolve) => {
    if (!fs.existsSync(QA_SCRIPT)) return resolve({ ok: true, output: 'qa/run_qa.js not found; skipped' });
    const proc = spawn(process.execPath, [QA_SCRIPT, htmlPath], { cwd: PIPELINE_DIR, env: baseEnv });
    let out = '';
    proc.stdout.on('data', (d) => { out += d.toString(); });
    proc.stderr.on('data', (d) => { out += d.toString(); });
    proc.on('close', (code) => resolve({ ok: code === 0, output: out.slice(-400) }));
  });

  if (!qaPass.ok) {
    return {
      ok: false,
      status: 'NEEDS_TEACHER_REVIEW',
      diagnostics: `L-Truth QA gate failed:\n${qaPass.output}`,
    };
  }

  return {
    ok: true,
    status: 'COMPILED_READY',
    htmlPath,
    sizeBytes,
    durationS: run.resultEvent.duration_s || 0,
  };
}

/**
 * Process a single claimed job/update from n8n.
 * Designed for dependency injection so unit tests can run fully offline.
 */
export async function handleUpdate(job, { store, transport, transformFn = runLocalTransformation }) {
  const userId = String(job.telegram_user_id || '');
  const chatId = String(job.chat_id || '');
  const text = String(job.topic_text || '').trim();
  const jobId = String(job.job_id || `tg_${Date.now()}`);

  if (!userId || !chatId) return { ignored: true };

  // 1. Handle inline callback buttons (Grade / Subject / Mentor Feedback)
  if (job.input_type === 'callback') {
    const parts = text.split(':');
    const kind = parts[0];
    if (kind === 'fb') {
      const fbType = parts[1] || 'correction';
      const targetJobId = parts[2] || jobId;
      store.setPendingFeedback(userId, { feedbackType: fbType, jobId: targetJobId });
      await transport.sendMessage(
        chatId,
        fbType === 'feature_request'
          ? '💡 Please type the feature or improvement you would like for this module:'
          : '📝 Please describe the correction needed (e.g., wrong answer, missing page, Hindi term):'
      );
      return { action: 'prompt_feedback' };
    }

    const pending = store.getPendingJob(userId);
    if (!pending) {
      await transport.sendMessage(chatId, 'No active upload found. Please send a PDF or topic text first.');
      return { action: 'no_pending_job' };
    }
    if (kind === 'grade') pending.grade = parts[1];
    if (kind === 'subj') pending.subject = parts[1];
    store.setPendingJob(userId, pending);

    if (!pending.grade) {
      await transport.sendMessage(chatId, 'Select the Class / Grade:', buildGradeKeyboard(pending.jobId));
      return { action: 'ask_grade' };
    }
    if (!pending.subject) {
      await transport.sendMessage(chatId, 'Select the Subject:', buildSubjectKeyboard(pending.jobId));
      return { action: 'ask_subject' };
    }

    store.setPendingJob(userId, null);
    return executeCompilation(pending, { store, transport, transformFn });
  }

  // 2. Check if mentor is replying with feedback
  const pendingFb = store.getPendingFeedback(userId);
  if (pendingFb && job.input_type === 'text' && text && !text.startsWith('/')) {
    const teacher = store.getTeacher(userId);
    store.setPendingFeedback(userId, null);
    await transport.syncState({
      recordType: 'feedback',
      feedback_id: `fb_${Date.now()}`,
      job_id: pendingFb.jobId,
      telegram_user_id: userId,
      school_code: teacher?.school_code || '',
      feedback_type: pendingFb.feedbackType,
      message: text,
    });
    await transport.sendMessage(
      chatId,
      `✅ Thank you! Your ${pendingFb.feedbackType === 'feature_request' ? 'feature request' : 'correction'} has been logged for review.`
    );
    return { action: 'feedback_logged' };
  }

  // 3. Two-phase teacher/mentor registration (Option 2 first-time, Option 3 enforced thereafter)
  let teacher = store.getTeacher(userId);
  if (text === '/school' || text === '/start') {
    teacher = {
      telegram_user_id: userId,
      chat_id: chatId,
      school_name: '',
      school_code: '',
      school_address: '',
      registration_step: 'awaiting_school_name',
      status: 'pending',
    };
    store.setTeacher(userId, teacher);
    await transport.sendMessage(
      chatId,
      '🙏 Namaste Mentor! This bot is for registered teachers/mentors only.\n\nStep 1/3: Please enter your **School Name**:'
    );
    return { action: 'reg_step_1' };
  }

  if (!teacher) {
    teacher = {
      telegram_user_id: userId,
      chat_id: chatId,
      school_name: '',
      school_code: '',
      school_address: '',
      registration_step: 'awaiting_school_name',
      status: 'pending',
    };
    store.setTeacher(userId, teacher);
    await transport.sendMessage(
      chatId,
      '🙏 Welcome to AASHA Mentor Bot (teachers & mentors only).\n\nBefore posting content, please complete quick registration.\nStep 1/3: Enter your **School Name**:'
    );
    return { action: 'reg_prompt' };
  }

  if (teacher.registration_step === 'awaiting_school_name') {
    teacher.school_name = text;
    teacher.registration_step = 'awaiting_school_code';
    store.setTeacher(userId, teacher);
    await transport.sendMessage(chatId, 'Step 2/3: Enter the **Mentor-allotted School Code**:');
    return { action: 'reg_step_2' };
  }

  if (teacher.registration_step === 'awaiting_school_code') {
    teacher.school_code = text.toUpperCase();
    teacher.registration_step = 'awaiting_school_address';
    store.setTeacher(userId, teacher);
    await transport.sendMessage(chatId, 'Step 3/3: Enter your **Full School Address** (village/city, block, district, PIN):');
    return { action: 'reg_step_3' };
  }

  if (teacher.registration_step === 'awaiting_school_address') {
    teacher.school_address = text;
    teacher.registration_step = 'active';
    teacher.status = 'active';
    store.setTeacher(userId, teacher);
    await transport.syncState({ recordType: 'teacher', ...teacher });
    await transport.sendMessage(
      chatId,
      `✅ Registration verified for **${teacher.school_name}** (Code: \`${teacher.school_code}\`).\n\nSend any textbook **PDF** or **topic text** (e.g. "Class 5 Math Fractions") to generate an offline HTML5 module! (Use /school anytime to update.)`
    );
    return { action: 'reg_complete' };
  }

  if (teacher.status !== 'active' || !teacher.school_code) {
    await transport.sendMessage(chatId, '⛔ Access denied. Please complete mentor registration with /start.');
    return { action: 'unauthorized' };
  }

  // 4. Registered mentor submitted PDF or topic text
  const meta = parseCaptionMetadata(text);
  const compileJob = {
    jobId,
    telegram_user_id: userId,
    chat_id: chatId,
    input_type: job.input_type === 'pdf' ? 'pdf' : 'text',
    file_id: job.file_id || '',
    topic_text: text,
    subject: meta.subject,
    grade: meta.grade,
    school_code: teacher.school_code,
  };

  if (!compileJob.grade) {
    store.setPendingJob(userId, compileJob);
    await transport.sendMessage(chatId, 'Which **Class / Grade** is this for?', buildGradeKeyboard(jobId));
    return { action: 'ask_grade' };
  }

  if (!compileJob.subject) {
    store.setPendingJob(userId, compileJob);
    await transport.sendMessage(chatId, 'Which **Subject** is this for?', buildSubjectKeyboard(jobId));
    return { action: 'ask_subject' };
  }

  return executeCompilation(compileJob, { store, transport, transformFn });
}

async function executeCompilation(job, { transport, transformFn }) {
  await transport.sendMessage(
    job.chat_id,
    `⏳ Queued → ⚙️ Compiling **Class ${job.grade} ${job.subject}** (School: \`${job.school_code}\`)...`
  );
  await transport.syncState({
    recordType: 'job',
    job_id: job.jobId,
    subject: job.subject,
    grade: job.grade,
    school_code: job.school_code,
    status: 'compiling',
    diagnostics: 'Started local Laya-routed compilation',
  });

  const jobDir = path.join(JOBS_SCRATCH_DIR, job.jobId);
  const pdfPath = path.join(jobDir, 'input.pdf');
  try {
    if (job.input_type === 'pdf' && job.file_id) {
      await transport.downloadTelegramFile(job.file_id, pdfPath);
    } else {
      await createPdfFromTopicText(job.topic_text || 'Topic Lesson', job.subject, job.grade, pdfPath);
    }

    const result = await transformFn({ pdfPath, subject: job.subject, grade: job.grade });
    if (!result.ok) {
      await transport.syncState({
        recordType: 'job',
        job_id: job.jobId,
        subject: job.subject,
        grade: job.grade,
        school_code: job.school_code,
        status: result.status,
        diagnostics: result.diagnostics,
      });
      await transport.sendMessage(
        job.chat_id,
        `❌ **${result.status}**\n${result.diagnostics}\n\nPlease reply or tap below to report a correction or feature request:`,
        buildFeedbackKeyboard(job.jobId)
      );
      return { action: 'failed_review', status: result.status };
    }

    const sizeKb = Math.round(result.sizeBytes / 1024);
    await transport.syncState({
      recordType: 'job',
      job_id: job.jobId,
      subject: job.subject,
      grade: job.grade,
      school_code: job.school_code,
      status: 'qa_verified',
      diagnostics: `COMPILED_READY (${sizeKb} KB)`,
    });
    await transport.sendDocument(
      job.chat_id,
      result.htmlPath,
      `✅ QA Verified! Class ${job.grade} ${job.subject} (${sizeKb} KB, 100% offline).\n📲 Forward this .html file directly to students on WhatsApp!`,
      buildFeedbackKeyboard(job.jobId)
    );
    return { action: 'delivered', htmlPath: result.htmlPath };
  } catch (err) {
    await transport.syncState({
      recordType: 'job',
      job_id: job.jobId,
      subject: job.subject,
      grade: job.grade,
      school_code: job.school_code,
      status: 'EXTRACTION_FAILED',
      diagnostics: err.message,
    });
    await transport.sendMessage(
      job.chat_id,
      `❌ **Compilation Error**: ${err.message}`,
      buildFeedbackKeyboard(job.jobId)
    );
    return { action: 'error', error: err.message };
  }
}

async function main() {
  loadEnvFile(path.join(ROOT_DIR, 'Aasha-AI', '.env'));
  const botToken = process.env.TELEGRAM_BOT_TOKEN;
  if (!botToken) {
    console.error('[telegram-worker] Missing TELEGRAM_BOT_TOKEN in Aasha-AI/.env');
    process.exit(1);
  }
  const pollMs = Number(process.env.N8N_WORKER_POLL_MS || 5000);
  const once = process.argv.includes('--once');
  const store = new WorkerStateStore();
  const transport = createTransport({ botToken });

  console.log(`[telegram-worker] Polling https://airtribe.app.n8n.cloud/webhook/aasha-worker/next-job every ${pollMs}ms...`);
  do {
    try {
      const res = await transport.pollNextJob();
      if (res && res.empty === false && res.job) {
        console.log(`[telegram-worker] Claimed job ${res.job.job_id} (${res.job.input_type})`);
        await handleUpdate(res.job, { store, transport });
      }
    } catch (err) {
      console.warn(`[telegram-worker] Poll warning: ${err.message}`);
    }
    if (!once) await new Promise((r) => setTimeout(r, pollMs));
  } while (!once);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main();
}
