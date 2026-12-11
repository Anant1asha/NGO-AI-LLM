#!/usr/bin/env node
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  parseCaptionMetadata,
  isWithinBundleCeiling,
  WorkerStateStore,
  handleUpdate,
} from '../scripts/telegram_n8n_worker.mjs';

function makeMockTransport() {
  const sentMessages = [];
  const sentDocuments = [];
  const syncedPayloads = [];
  const downloadedFiles = [];

  return {
    sentMessages,
    sentDocuments,
    syncedPayloads,
    downloadedFiles,
    async sendMessage(chatId, text, replyMarkup = null) {
      sentMessages.push({ chatId, text, replyMarkup });
      return { ok: true };
    },
    async sendDocument(chatId, filePath, caption, replyMarkup = null) {
      sentDocuments.push({ chatId, filePath, caption, replyMarkup });
      return { ok: true };
    },
    async downloadTelegramFile(fileId, destPath) {
      fs.mkdirSync(path.dirname(destPath), { recursive: true });
      fs.writeFileSync(destPath, '%PDF-1.4 mock', 'utf8');
      downloadedFiles.push({ fileId, destPath });
      return destPath;
    },
    async syncState(payload) {
      syncedPayloads.push(payload);
      return { status: 200 };
    },
  };
}

async function runTests() {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aasha-tg-test-'));
  const statePath = path.join(tmpDir, 'state.json');
  const store = new WorkerStateStore(statePath);

  // 1. Metadata parsing
  assert.deepEqual(parseCaptionMetadata('Class 5 Math Fractions'), { subject: 'math', grade: '5' });
  assert.deepEqual(parseCaptionMetadata('chapter.pdf'), { subject: null, grade: null });

  // 2. 20 MiB ceiling check
  assert.equal(isWithinBundleCeiling(0), false);
  assert.equal(isWithinBundleCeiling(20_971_520), true);
  assert.equal(isWithinBundleCeiling(20_971_521), false);

  // 3. Two-phase registration
  const t1 = makeMockTransport();
  await handleUpdate(
    { job_id: 'tg_1', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'text', topic_text: '/start' },
    { store, transport: t1 }
  );
  await handleUpdate(
    { job_id: 'tg_2', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'text', topic_text: 'Govt Primary School' },
    { store, transport: t1 }
  );
  await handleUpdate(
    { job_id: 'tg_3', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'text', topic_text: 'MNT-402' },
    { store, transport: t1 }
  );
  const regRes = await handleUpdate(
    { job_id: 'tg_4', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'text', topic_text: 'Block Rampur, Sitapur, UP 261001' },
    { store, transport: t1 }
  );
  assert.equal(regRes.action, 'reg_complete');
  assert.equal(store.getTeacher('u100').school_code, 'MNT-402');
  assert.equal(t1.syncedPayloads.at(-1).recordType, 'teacher');

  // 4. PDF upload without caption -> inline Grade & Subject -> compile & deliver .html
  const t2 = makeMockTransport();
  const dummyHtml = path.join(tmpDir, 'out.html');
  fs.writeFileSync(dummyHtml, '<html><body>OK</body></html>', 'utf8');
  const mockPassTransform = async () => ({
    ok: true,
    status: 'COMPILED_READY',
    htmlPath: dummyHtml,
    sizeBytes: 1200,
  });

  const rAskGrade = await handleUpdate(
    { job_id: 'tg_5', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'pdf', file_id: 'f_abc', topic_text: '' },
    { store, transport: t2, transformFn: mockPassTransform }
  );
  assert.equal(rAskGrade.action, 'ask_grade');

  const rAskSubj = await handleUpdate(
    { job_id: 'tg_6', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'callback', topic_text: 'grade:6:tg_5' },
    { store, transport: t2, transformFn: mockPassTransform }
  );
  assert.equal(rAskSubj.action, 'ask_subject');

  const rDeliver = await handleUpdate(
    { job_id: 'tg_7', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'callback', topic_text: 'subj:science:tg_5' },
    { store, transport: t2, transformFn: mockPassTransform }
  );
  assert.equal(rDeliver.action, 'delivered');
  assert.equal(t2.sentDocuments.length, 1);
  assert.equal(t2.sentDocuments[0].filePath, dummyHtml);

  // 5. Fail-closed QA failure -> no document sent + mentor feedback logged
  const t3 = makeMockTransport();
  const mockFailTransform = async () => ({
    ok: false,
    status: 'NEEDS_TEACHER_REVIEW',
    diagnostics: 'L-Truth Rule #1 spoiler detected on Q3',
  });
  const rFail = await handleUpdate(
    { job_id: 'tg_8', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'pdf', file_id: 'f_bad', topic_text: 'Class 4 Math' },
    { store, transport: t3, transformFn: mockFailTransform }
  );
  assert.equal(rFail.action, 'failed_review');
  assert.equal(t3.sentDocuments.length, 0);
  assert.ok(t3.sentMessages.at(-1).replyMarkup.inline_keyboard[0][0].callback_data.startsWith('fb:correction:'));

  await handleUpdate(
    { job_id: 'tg_9', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'callback', topic_text: 'fb:correction:tg_8' },
    { store, transport: t3 }
  );
  const rFb = await handleUpdate(
    { job_id: 'tg_10', telegram_user_id: 'u100', chat_id: 'c100', input_type: 'text', topic_text: 'Q3 answer key on page 12 is 42, not 24' },
    { store, transport: t3 }
  );
  assert.equal(rFb.action, 'feedback_logged');
  const fbSync = t3.syncedPayloads.find((p) => p.recordType === 'feedback');
  assert.ok(fbSync);
  assert.equal(fbSync.school_code, 'MNT-402');

  fs.rmSync(tmpDir, { recursive: true, force: true });
  console.log('ALL 5 TELEGRAM + N8N WORKER TESTS PASSED!');
}

runTests().catch((err) => {
  console.error(err);
  process.exit(1);
});
