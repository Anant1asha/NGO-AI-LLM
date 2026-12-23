import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createRequire } from "node:module";

async function fetchWithRetry(url, init = {}, attempts = 3) {
  let lastErr;
  for (let i = 1; i <= attempts; i++) {
    try {
      const headers = { ...(init.headers || {}), Connection: "close" };
      return await fetch(url, { ...init, headers });
    } catch (err) {
      lastErr = err;
      const code = err?.cause?.code || err?.code || "";
      if (i < attempts && (code === "ECONNRESET" || code === "EPIPE" || /fetch failed/i.test(String(err?.message || "")))) {
        await new Promise((r) => setTimeout(r, 150 * i));
        continue;
      }
      throw err;
    }
  }
  throw lastErr;
}

const require = createRequire(import.meta.url);
const Database = require("../Aasha-AI/server/node_modules/better-sqlite3");

const REPO_ROOT = process.cwd();
const HITL_QUEUE_DIR = path.join(REPO_ROOT, "HITL_REVIEW_QUEUE");
const VERIFIED_MODULES_DIR = path.join(REPO_ROOT, "Aasha-AI", "dist", "verified_offline_modules");

function findPdfRecursive(roots, filename) {
  for (const root of roots) {
    if (!root || !fs.existsSync(root)) continue;
    const stack = [root];
    while (stack.length) {
      const cur = stack.pop();
      for (const entry of fs.readdirSync(cur, { withFileTypes: true })) {
        const full = path.join(cur, entry.name);
        if (entry.isDirectory()) stack.push(full);
        else if (entry.isFile() && entry.name.toLowerCase() === filename.toLowerCase()) return full;
      }
    }
  }
  return null;
}

const pdfSearchRoots = [
  process.env.AASHA_PDF_DIR || "",
  path.join(REPO_ROOT, "Aasha-AI", "content", "pdfs"),
  path.resolve(REPO_ROOT, "..", "artifacts", "file_generation", "ttl=63d", "intermediate", "drive_pdfs"),
];

const CHAPTERS = [
  {
    chapterId: "NCERT-G06-MATH-CH01-PROOF",
    title: "Patterns in Mathematics",
    subject: "math",
    grade: 6,
    board: "NCERT",
    pdfName: "fegp101.pdf",
    minPages: 15,
    minExercises: 20,
  },
  {
    chapterId: "NCERT-G03-EVS-CH01-PROOF",
    title: "Our Families and Communities",
    subject: "science",
    grade: 3,
    board: "NCERT",
    pdfName: "ceev101.pdf",
    minPages: 15,
    minExercises: 4,
  },
];

const resolvedChapters = CHAPTERS.map((ch) => ({
  ...ch,
  pdfPath: findPdfRecursive(pdfSearchRoots, ch.pdfName),
}));

const missingPdfs = resolvedChapters.filter((c) => !c.pdfPath);
if (missingPdfs.length > 0) {
  console.log(`⚠️ Skipping real-PDF E2E proof (PDFs not cached locally: ${missingPdfs.map((m) => m.pdfName).join(", ")})`);
  process.exit(0);
}

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "aasha-teacher-student-impact-e2e-"));
process.env.AASHA_DB_PATH = path.join(tmpDir, "e2e_proof.db");

const { buildServer } = await import("../Aasha-AI/server/server.js");
const { submitKpackDiagnosticAttempt, renderKpackViewerHtml } = await import(
  "../Aasha-AI/aasha-student-pwa/src/features/verified_modules_hub.js"
);

const app = buildServer();
const baseUrl = await app.listen({ port: 0, host: "127.0.0.1" });
const cleanupFiles = [];
const proofReport = [];

try {
  let expectedBalance = 0;

  for (const ch of resolvedChapters) {
    const outDir = path.join(tmpDir, ch.chapterId);
    fs.mkdirSync(outDir, { recursive: true });
    fs.mkdirSync(HITL_QUEUE_DIR, { recursive: true });

    // 1. Compile real PDF -> HTML5 Arena/Learning + verify-gate.mjs
    const htmlStdout = execFileSync(
      "python3",
      [
        path.join(REPO_ROOT, "src/aasha/orchestrator/book_to_html_compiler.py"),
        "--title", ch.title,
        "--subject", ch.subject,
        "--grade", String(ch.grade),
        "--board", ch.board,
        "--input", ch.pdfPath,
        "--output-dir", outDir,
      ],
      { cwd: REPO_ROOT, env: { ...process.env, PYTHONPATH: path.join(REPO_ROOT, "src") }, encoding: "utf-8" }
    );
    const htmlRes = JSON.parse(htmlStdout.trim().split("\n").pop());
    assert.equal(htmlRes.ok, true, `${ch.chapterId}: HTML5 compile must pass`);
    assert.equal(htmlRes.assessment_contract_passed, true, `${ch.chapterId}: HTML5 assessment contract must pass`);
    assert.equal(htmlRes.zero_external_urls, true, `${ch.chapterId}: HTML5 must have 0 external URLs`);
    assert.equal(htmlRes.under_20mib, true, `${ch.chapterId}: HTML5 must be <= 20 MiB`);

    const arenaGate = JSON.parse(
      execFileSync("node", [path.join(REPO_ROOT, "scripts/verify-gate.mjs"), htmlRes.arena_html], {
        cwd: REPO_ROOT,
        encoding: "utf-8",
      }).trim()
    );
    assert.equal(arenaGate.ok, true, `${ch.chapterId}: verify-gate.mjs Arena must pass`);

    // 2. Compile real PDF -> .kpack v2 staged in HITL_REVIEW_QUEUE/ (PENDING_REVIEW)
    const kpackStdout = execFileSync(
      "node",
      [
        path.join(REPO_ROOT, "scripts/aasha_lean_5stage_compiler.mjs"),
        "--chapter-id", ch.chapterId,
        "--title", ch.title,
        "--subject", ch.subject,
        "--grade", String(ch.grade),
        "--board", ch.board,
        "--input", ch.pdfPath,
        "--out-dir", outDir,
        "--hitl-dir", HITL_QUEUE_DIR,
      ],
      { cwd: REPO_ROOT, encoding: "utf-8" }
    );
    const kpackRes = JSON.parse(kpackStdout.trim());
    assert.equal(kpackRes.ok, true);
    assert.equal(kpackRes.release_status, "PENDING_REVIEW");

    const kpackFilename = path.basename(kpackRes.staged_kpack_path);
    const deployedKpackPath = path.join(VERIFIED_MODULES_DIR, kpackFilename);
    cleanupFiles.push(kpackRes.staged_kpack_path, kpackRes.review_manifest_path, deployedKpackPath);

    const kpackGate = JSON.parse(
      execFileSync("node", [path.join(REPO_ROOT, "scripts/verify-gate.mjs"), "--kpack", kpackRes.staged_kpack_path], {
        cwd: REPO_ROOT,
        encoding: "utf-8",
      }).trim()
    );
    assert.equal(kpackGate.ok, true, `${ch.chapterId}: verify-gate.mjs --kpack must pass`);

    // 3. Governance gate MUST block unapproved promotion (HTTP 409)
    const blockedRes = await fetchWithRetry(`${baseUrl}/api/verified-modules/promote`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Connection: "close" },
      body: JSON.stringify({ filename: kpackFilename }),
    });
    assert.equal(blockedRes.status, 409, `${ch.chapterId}: unapproved promote must return 409`);
    const blockedJson = await blockedRes.json();
    assert.equal(blockedJson.error, "TEACHER_APPROVAL_REQUIRED");

    // 4. Teacher HITL Approval -> Promote to DEPLOYED
    const db = new Database(process.env.AASHA_DB_PATH);
    try {
      db.prepare(`
        INSERT INTO hitl_chapter_reviews (chapter_id, reviewer_id, decision, notes, review_sha256, reviewed_at)
        VALUES (?, ?, ?, ?, ?, ?)
      `).run(ch.chapterId, "teacher_hitl_01", "APPROVED", `Approved real NCERT ${ch.pdfName}`, `sha_${ch.chapterId}`, new Date().toISOString());
    } finally {
      db.close();
    }

    const promoteRes = await fetchWithRetry(`${baseUrl}/api/verified-modules/promote`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Connection: "close" },
      body: JSON.stringify({ filename: kpackFilename }),
    });
    assert.equal(promoteRes.status, 200);
    const promoteJson = await promoteRes.json();
    assert.equal(promoteJson.status, "promoted");
    assert.equal(promoteJson.governance_state, "DEPLOYED");

    // 5. Student Discovery & Bilingual .kpack Serve
    const serveRes = await fetchWithRetry(`${baseUrl}${promoteJson.launch_url}`);
    assert.equal(serveRes.status, 200);
    const servedKpack = await serveRes.json();
    assert.equal(servedKpack.release_status, "APPROVED");
    assert.ok(servedKpack.source_page_count >= ch.minPages, `${ch.chapterId}: expected >= ${ch.minPages} pages`);
    assert.ok(servedKpack.source_exercise_count >= ch.minExercises, `${ch.chapterId}: expected >= ${ch.minExercises} exercises`);
    assert.ok(
      servedKpack.diagnostic_questions.length >= servedKpack.source_exercise_count,
      `${ch.chapterId}: diagnostic_questions must satisfy source exercise parity`
    );

    // 6. Student Attempt -> Deterministic TEAS Evaluation + Idempotent Aasha Coins
    const q1 = servedKpack.diagnostic_questions[0];
    const teas1 = await submitKpackDiagnosticAttempt({
      kpack: servedKpack,
      question: q1,
      selectedOptIdx: q1.correct_index,
      hintUsedCount: 0,
      studentId: "student_e2e_real_01",
      apiBase: baseUrl,
      fetchFn: fetch,
    });
    expectedBalance += 100;
    assert.equal(teas1.ok, true);
    assert.equal(teas1.chapterMastery[ch.chapterId].M, 100);
    assert.equal(teas1.coinsAwarded, 100);
    assert.equal(teas1.balance, expectedBalance);

    // Replay duplicate attempt -> MUST be idempotent (0 duplicate coins)
    const teasDup = await submitKpackDiagnosticAttempt({
      kpack: servedKpack,
      question: q1,
      selectedOptIdx: q1.correct_index,
      hintUsedCount: 0,
      studentId: "student_e2e_real_01",
      apiBase: baseUrl,
      fetchFn: fetch,
    });
    assert.equal(teasDup.ok, true);
    assert.equal(teasDup.coinsAwarded, 0);
    assert.equal(teasDup.balance, expectedBalance);

    // Render Student PWA bilingual viewer with TEAS receipt
    const viewerHtml = renderKpackViewerHtml(servedKpack, {
      answers: { [q1.question_id]: q1.correct_index },
      teasReceipt: teas1,
    });
    assert.ok(viewerHtml.includes("kpack-teas-receipt") && viewerHtml.includes("Mastery 100%"));

    proofReport.push({
      chapterId: ch.chapterId,
      pdf: ch.pdfName,
      pages: servedKpack.source_page_count,
      exercises: servedKpack.source_exercise_count,
      questions: servedKpack.diagnostic_questions.length,
      htmlChapters: htmlRes.chapter_count,
      htmlFigures: htmlRes.figures_count,
      arenaBytes: arenaGate.bytes,
      kpackBytes: kpackGate.bytes,
      teasMasteryM: teas1.chapterMastery[ch.chapterId].M,
      coinsAwarded: teas1.coinsAwarded,
      idempotentReplayCoins: teasDup.coinsAwarded,
      studentBalance: teasDup.balance,
    });
  }

  console.log(JSON.stringify({ ok: true, proof: "TEACHER_TO_STUDENT_TO_IMPACT_REAL_PDFS", chapters: proofReport }, null, 2));
  console.log("✅ Teacher-to-Student-to-Impact E2E Proof (Class 6 Maths fegp101.pdf + Class 3 EVS ceev101.pdf) PASSED");
} finally {
  await app.close();
  for (const f of cleanupFiles) {
    if (f && fs.existsSync(f)) fs.unlinkSync(f);
  }
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
