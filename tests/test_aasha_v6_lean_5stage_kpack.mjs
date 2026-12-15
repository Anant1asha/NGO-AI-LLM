import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import {
  evaluateZeroNoOpDiff,
  compileKpack5Stage,
  stage4SelfHealingQaGates,
} from "../scripts/aasha_lean_5stage_compiler.mjs";
import { auditKpackBundle, MAX_KPACK_BUNDLE_BYTES } from "../scripts/verify-gate.mjs";

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "aasha-v6-kpack-"));

try {
  // 1. evaluateZeroNoOpDiff rejects docs-only and identical SHA-256
  assert.equal(evaluateZeroNoOpDiff({ changedFiles: ["README.md", "notes.txt"] }).valid, false);
  assert.equal(evaluateZeroNoOpDiff({ prevSha256: "abc", nextSha256: "abc" }).valid, false);
  assert.equal(evaluateZeroNoOpDiff({ prevSha256: "abc", nextSha256: "def" }).valid, true);

  // 2. Full 5-stage .kpack compilation with LaTeX math insulation ($P = F/A$)
  const outDir = path.join(tmpDir, "kpacks");
  const hitlDir = path.join(tmpDir, "HITL_REVIEW_QUEUE");
  const res = compileKpack5Stage({
    chapterId: "NCERT-G08-SCI-CH11-V6",
    title: "Force and Pressure",
    subject: "science",
    grade: 8,
    board: "NCERT",
    sourceText:
      "A push or pull is a force. Pressure is defined as $P = F / A$ in Pascals. Atmospheric pressure acts in all directions. Friction opposes relative motion between surfaces.",
    outDir,
    hitlDir,
    policyRules: {
      Allowed_Subtopics: ["Force", "Pressure", "Atmospheric Pressure"],
      Blocked_Keywords: ["forbidden_unsafe_term"],
      Admin_Helpline_SMS: "+91-9999999999",
    },
  });

  assert.equal(res.ok, true);
  assert.equal(res.release_status, "PENDING_REVIEW");
  assert.ok(fs.existsSync(res.staged_kpack_path));
  assert.ok(fs.existsSync(res.review_manifest_path));

  const kpack = JSON.parse(fs.readFileSync(res.staged_kpack_path, "utf-8"));
  assert.equal(kpack.bundle_format, "kpack_v2");
  assert.equal(kpack.release_status, "PENDING_REVIEW");
  assert.ok(kpack.tln_nodes.length >= 3 && kpack.tln_nodes.length <= 5);
  assert.equal(kpack.diagnostic_questions.length, 2);
  assert.ok(kpack.interactive_labs.length >= 2 && kpack.interactive_labs.length <= 4);
  assert.equal(kpack.sqlite_vec_index.quantization, "INT8");
  assert.ok(kpack.math_tokens.some((t) => t.token === "__AASHA_MATH_0__" && t.latex === "P = F / A"));
  assert.equal(kpack.llm_routing.endpoint_contract, "127.0.0.1:8000/v1");
  assert.equal(kpack.llm_routing.allow_cloud_api_fallback, false);

  const manifest = JSON.parse(fs.readFileSync(res.review_manifest_path, "utf-8"));
  assert.equal(manifest.release_status, "PENDING_REVIEW");
  assert.equal(manifest.auto_promote_blocked, true);

  // 3. CLI verify-gate.mjs --kpack verification
  const gateOut = execFileSync("node", ["scripts/verify-gate.mjs", "--kpack", res.staged_kpack_path], {
    encoding: "utf-8",
  });
  const gateJson = JSON.parse(gateOut);
  assert.equal(gateJson.ok, true);
  assert.equal(gateJson.mode, "kpack_v2");
  assert.ok(gateJson.bytes <= MAX_KPACK_BUNDLE_BYTES);
  assert.equal(gateJson.checks.zeroExternalUrls, true);
  assert.equal(gateJson.checks.zeroSpoilers, true);
  assert.equal(gateJson.checks.zeroMathCollisions, true);
  assert.equal(gateJson.checks.sqliteVecInt8Ok, true);

  // 4. Stage 4 self-healing removes external URLs & restores 44x44px touch targets
  const dirtyKpack = {
    ...kpack,
    interactive_labs: kpack.interactive_labs.map((l) => ({
      ...l,
      markup: '<div class="aasha-kpack-lab"><button>Unsafe https://cdn.example.com/x.js</button></div>',
    })),
  };
  const healedPath = path.join(tmpDir, "healed.kpack");
  const healedRes = stage4SelfHealingQaGates(dirtyKpack, healedPath, 2);
  assert.equal(healedRes.ok, true);
  assert.equal(auditKpackBundle(healedPath).ok, true);

  // 5. Real 2-page PDF -> IngestAgent -> 5-stage .kpack -> Strict PENDING_REVIEW -> APPROVED promote gate
  const pdfPath = path.join(tmpDir, "sample_v6.pdf");
  execFileSync("python3", [
    "-c",
    `from reportlab.pdfgen import canvas; c=canvas.Canvas('${pdfPath}'); c.drawString(72,720,'Force is a push or pull. Pressure equals force over area.'); c.showPage(); c.drawString(72,720,'Exercise 1: What is the SI unit of pressure?'); c.save()`,
  ]);
  const repoHitl = path.resolve(process.cwd(), "HITL_REVIEW_QUEUE");
  const repoVerified = path.resolve(process.cwd(), "dist", "verified_offline_modules");
  const kpackCid = "TMP_V6_PDF_KPACK";
  const kpackFilename = `${kpackCid}.kpack`;
  const stagedRepoKpack = path.join(repoHitl, kpackFilename);
  const stagedRepoManifest = path.join(repoHitl, `${kpackCid}.review_manifest.json`);
  const deployedRepoKpack = path.join(repoVerified, kpackFilename);

  const pdfRes = compileKpack5Stage({
    chapterId: kpackCid,
    title: "Force and Pressure",
    subject: "science",
    grade: 8,
    board: "NCERT",
    sourcePath: pdfPath,
    outDir,
    hitlDir: repoHitl,
  });
  assert.equal(pdfRes.ok, true);
  const pdfKpack = JSON.parse(fs.readFileSync(stagedRepoKpack, "utf-8"));
  assert.equal(pdfKpack.source_page_count, 2);
  assert.ok(pdfKpack.insulated_text.includes("Force is a push or pull"));

  process.env.AASHA_DB_PATH = path.join(tmpDir, "v6_gov.db");
  const { buildServer } = await import("../Aasha-AI/server/server.js");
  const { createRequire } = await import("node:module");
  const require = createRequire(import.meta.url);
  const Database = require("../Aasha-AI/server/node_modules/better-sqlite3");
  const app = buildServer();
  const baseUrl = await app.listen({ port: 0, host: "127.0.0.1" });
  try {
    // 5a. Must block PENDING_REVIEW .kpack without APPROVED review
    const blkRes = await fetch(`${baseUrl}/api/verified-modules/promote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: kpackFilename }),
    });
    assert.equal(blkRes.status, 409);
    const blkJson = await blkRes.json();
    assert.equal(blkJson.error, "TEACHER_APPROVAL_REQUIRED");

    // 5b. Approve in hitl_chapter_reviews -> promotes to DEPLOYED
    const testDb = new Database(process.env.AASHA_DB_PATH);
    try {
      testDb.prepare(`
        INSERT INTO hitl_chapter_reviews (chapter_id, reviewer_id, decision, notes, review_sha256, reviewed_at)
        VALUES (?, ?, ?, ?, ?, ?)
      `).run(kpackCid, "admin_01", "APPROVED", "Verified v6 kpack", "sha_kpack_1", new Date().toISOString());
    } finally {
      testDb.close();
    }

    const okRes = await fetch(`${baseUrl}/api/verified-modules/promote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: kpackFilename }),
    });
    assert.equal(okRes.status, 200);
    const okJson = await okRes.json();
    assert.equal(okJson.status, "promoted");
    assert.equal(okJson.governance_state, "DEPLOYED");
    const deployedJson = JSON.parse(fs.readFileSync(deployedRepoKpack, "utf-8"));
    assert.equal(deployedJson.release_status, "APPROVED");
  } finally {
    await app.close();
    for (const f of [stagedRepoKpack, stagedRepoManifest, deployedRepoKpack]) {
      if (fs.existsSync(f)) fs.unlinkSync(f);
    }
  }

  console.log("✅ AASHA AIOS v6 Lean 5-Stage .kpack Compiler & --kpack Gate Test PASSED");
} finally {
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
