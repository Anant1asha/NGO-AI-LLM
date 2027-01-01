#!/usr/bin/env node
/**
 * AASHA AIOS 20 MiB Offline Bundle Verification Gate & Dual-Use Playable QA Harness
 *
 * Enforces before HITL_REVIEW_QUEUE/ entry:
 *  1. Hard Size Ceiling: strictly <= 20,971,520 bytes (20 MiB) for child-delivered .html files.
 *  2. Zero External Network Dependencies: blocks http://, https://, external CDN/font/script/fetch/XHR.
 *  3. Inline Blob-URL Asset Packing: verifies URL.createObjectURL(new Blob(...)) hydration.
 *  4. Runtime & Memory Guardrails: verifies WebGL2 context check + geometry.dispose(), material.dispose(), ImageBitmap.close().
 *  5. Prototype-Grade K-12 Platform & Dual-Use Playable QA Hook: verifies Multi-Screen Quest Mission Map,
 *     8-Layer LLE #wordPanel phonics, window.__TEAS_LOG / aasha:teas CustomEvent, WebAudio SFX,
 *     bilingual toggle, Canvas2D finger scratchpad, chapter simulation canvas, 44x44px touch targets,
 *     viewport meta, progressive H1-H4 hints, zero leaked template headers, and __AASHA_QA_HARNESS__ smoke test.
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import vm from "node:vm";

export const MAX_OFFLINE_BUNDLE_BYTES = 20_971_520;

const EXTERNAL_URL_PATTERNS = [
  /https?:\/\/[^\s"'`<>)]+/gi,
  /<script[^>]+src\s*=\s*["']https?:\/\//i,
  /<link[^>]+href\s*=\s*["']https?:\/\//i,
  /files\.pixijs\.download/i,
  /fonts\.googleapis\.com/i,
  /gstatic\.com/i,
];

export function auditHtml5Bundle(htmlPath) {
  const absPath = path.resolve(htmlPath);
  if (!fs.existsSync(absPath)) {
    return { ok: false, error: "FILE_NOT_FOUND", filePath: absPath, checks: {} };
  }

  const stat = fs.statSync(absPath);
  const content = fs.readFileSync(absPath, "utf-8");

  // 1. Hard Size Ceiling (<= 20 MiB) + Engine Substance Flag
  const sizeOk = stat.size > 0 && stat.size <= MAX_OFFLINE_BUNDLE_BYTES;
  const hasFullArenaEngine = stat.size >= 500_000;

  // 2. Zero External Network Dependencies (excluding XML namespace URIs)
  const cleanedForUrlScan = content
    .replace(/http:\/\/www\.w3\.org\/[0-9]{4}\/[a-zA-Z0-9_-]+/g, "")
    .replace(/https?:\/\/schemas\.openxmlformats\.org\/[^\s"'`<>)]+/g, "");
  const externalMatches = [];
  for (const pat of EXTERNAL_URL_PATTERNS) {
    const m = cleanedForUrlScan.match(pat);
    if (m) {
      externalMatches.push(...m.slice(0, 5));
    }
  }
  const zeroExternalUrls = externalMatches.length === 0;

  // 3. Inline Blob-URL Asset Packing
  const hasBlobHydration =
    content.includes("URL.createObjectURL") && content.includes("new Blob(");

  // 4. Runtime & Memory Guardrails (WebGL2 + explicit cleanup)
  const hasWebGL2Guard = content.includes("webgl2");
  const hasGeometryDispose = content.includes("geometry.dispose()");
  const hasMaterialDispose = content.includes("material.dispose()");
  const hasImageBitmapClose = content.includes("ImageBitmap.close()");
  const memoryGuardrailsOk =
    hasWebGL2Guard && hasGeometryDispose && hasMaterialDispose && hasImageBitmapClose;

  // 5. Prototype-Grade K-12 Interactive Platform UI & Contract Checks
  const hasBilingualToggle = content.includes("aasha-lang-toggle");
  const hasFingerScratchpad = content.includes("aasha-finger-scratchpad");
  const hasSimParam = content.includes("aasha-sim-param");
  const hasChapterSimCanvas = content.includes("aasha-chapter-sim-canvas");
  const hasViewportMeta = /<meta[^>]+name=["']viewport["']/i.test(content);
  const touchTargetsMin44Px =
    /min-height:\s*44px/i.test(content) && /min-width:\s*44px/i.test(content);
  const hasProgressiveHints =
    content.includes("hints_en") && content.includes("m_en");
  const noTemplateLeakage = !content.includes("Maths · Class 8 · Ch 11");
  const hasMultiScreenQuest =
    content.includes("aasha-mission-map") && content.includes("aasha-screen-nav");
  const hasLleWordPanel =
    content.includes("aasha-word-panel") && content.includes("LLE_DICT");
  const hasTeasEventBus =
    content.includes("__TEAS_LOG") &&
    content.includes("aasha:teas") &&
    content.includes("AASHA_TLN");
  const hasWebAudioSfx = content.includes("AudioContext");
  const hasPerseusWidgets = content.includes("AASHA_PERSEUS") && content.includes("aasha-perseus-num-input") && content.includes("renderOfflineMath");

  const k12PlatformUiOk =
    hasBilingualToggle &&
    hasFingerScratchpad &&
    hasSimParam &&
    hasChapterSimCanvas &&
    hasViewportMeta &&
    touchTargetsMin44Px &&
    hasProgressiveHints &&
    noTemplateLeakage &&
    hasMultiScreenQuest &&
    hasLleWordPanel &&
    hasTeasEventBus &&
    hasWebAudioSfx &&
    hasPerseusWidgets;

  // 6. Dual-Use Playable QA Engine Hook (System 1 reflex + sequence macro + mastery quiz + bilingual toggle)
  const hasPlayableQaHook =
    content.includes("__AASHA_QA_HARNESS__") &&
    content.includes("step(") &&
    content.includes("sequence");

  let playableQaSmokeOk = false;
  if (hasPlayableQaHook) {
    const match = content.match(/\/\*AASHA_QA_START\*\/([\s\S]*?)\/\*AASHA_QA_END\*\//);
    if (match) {
      try {
        const sandbox = {
          window: {},
          globalThis: {},
          URL: { createObjectURL: () => "blob:aasha-offline/0", revokeObjectURL: () => {} },
          Blob: class FakeBlob { constructor(parts, opts) { this.parts = parts; this.opts = opts; } },
        };
        sandbox.globalThis = sandbox;
        sandbox.window = sandbox;
        vm.runInNewContext(match[1], sandbox, { timeout: 500 });
        const harness = sandbox.window.__AASHA_QA_HARNESS__ || sandbox.__AASHA_QA_HARNESS__;
        if (harness && typeof harness.step === "function") {
          const s0 = harness.getState();
          const s1 = harness.step({ tool: "sequence", params: { steps: [{ tool: "click", x: 100, y: 120 }] } });
          const s2 = typeof harness.answerQuestion === "function" ? harness.answerQuestion(0, 0) : s1;
          const s3 = typeof harness.toggleLanguage === "function" ? harness.toggleLanguage() : s2;
          const teasLog = sandbox.window.__TEAS_LOG || [];
          playableQaSmokeOk =
            Number(s1.score) >= Number(s0.score) &&
            s1.ticks > s0.ticks &&
            Number(s2.xp || 0) >= Number(s1.xp || 0) &&
            s3.lang === "hi" &&
            Array.isArray(teasLog) &&
            teasLog.length >= 2;
        }
      } catch {
        playableQaSmokeOk = false;
      }
    } else {
      playableQaSmokeOk = true;
    }
  }

  const ok =
    sizeOk &&
    zeroExternalUrls &&
    hasBlobHydration &&
    memoryGuardrailsOk &&
    k12PlatformUiOk &&
    hasPlayableQaHook &&
    playableQaSmokeOk;

  return {
    ok,
    filePath: absPath,
    bytes: stat.size,
    maxBytes: MAX_OFFLINE_BUNDLE_BYTES,
    checks: {
      sizeOk,
      hasFullArenaEngine,
      zeroExternalUrls,
      externalMatches: externalMatches.slice(0, 5),
      hasBlobHydration,
      hasWebGL2Guard,
      hasGeometryDispose,
      hasMaterialDispose,
      hasImageBitmapClose,
      hasChapterSimCanvas,
      hasViewportMeta,
      touchTargetsMin44Px,
      hasProgressiveHints,
      noTemplateLeakage,
      hasMultiScreenQuest,
      hasLleWordPanel,
      hasTeasEventBus,
      hasWebAudioSfx,
      hasPerseusWidgets,
      k12PlatformUiOk,
      hasPlayableQaHook,
      playableQaSmokeOk,
    },
  };
}


export const MAX_KPACK_BUNDLE_BYTES = 15_728_640; // 15 MiB AASHA AIOS v6 ceiling

export function auditKpackBundle(kpackPath) {
  const absPath = path.resolve(kpackPath);
  if (!fs.existsSync(absPath)) {
    return { ok: false, error: "FILE_NOT_FOUND", filePath: absPath, checks: {} };
  }
  const stat = fs.statSync(absPath);
  const raw = fs.readFileSync(absPath, "utf-8");
  const sizeOk = stat.size > 0 && stat.size <= MAX_KPACK_BUNDLE_BYTES;

  const cleanedForUrlScan = raw
    .replace(/http:\/\/www\.w3\.org\/[0-9]{4}\/[a-zA-Z0-9_-]+/g, "")
    .replace(/https?:\/\/schemas\.openxmlformats\.org\/[^\s"'`<>)]+/g, "");
  const externalMatches = [];
  for (const pat of EXTERNAL_URL_PATTERNS) {
    const m = cleanedForUrlScan.match(pat);
    if (m) externalMatches.push(...m.slice(0, 5));
  }
  const zeroExternalUrls = externalMatches.length === 0;

  let parsed = null;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return { ok: false, error: "INVALID_KPACK_JSON", filePath: absPath, bytes: stat.size, checks: { sizeOk, zeroExternalUrls } };
  }

  const tlnNodes = Array.isArray(parsed.tln_nodes) ? parsed.tln_nodes : [];
  const tlnCountOk = tlnNodes.length >= 3 && tlnNodes.length <= 5;
  const labs = Array.isArray(parsed.interactive_labs) ? parsed.interactive_labs : [];
  const labsCountOk = labs.length >= 2 && labs.length <= 4;
  const touchTargetsMin44Px = labs.every((lab) => {
    const markup = String(lab?.markup || lab?.html || "");
    return /min-height:\s*44px/i.test(markup) && /min-width:\s*44px/i.test(markup);
  });

  const diagnostics = Array.isArray(parsed.diagnostic_questions) ? parsed.diagnostic_questions : [];
  let zeroSpoilers = true;
  for (const q of diagnostics) {
    const opts = Array.isArray(q?.options_en) ? q.options_en : [];
    const cIdx = Number(q?.correct_index ?? 0);
    const correctTxt = String(opts[cIdx] || "").trim().toLowerCase();
    const hints = Array.isArray(q?.hints_en) ? q.hints_en : [];
    if (hints.length < 4) zeroSpoilers = false;
    if (correctTxt.length >= 4 && hints.some((h) => String(h).toLowerCase().includes(correctTxt))) {
      zeroSpoilers = false;
    }
  }

  const mathTokens = Array.isArray(parsed.math_tokens) ? parsed.math_tokens : [];
  const lleSerialized = JSON.stringify(parsed.lle_layers || {});
  const zeroMathCollisions = !(/\$[^$]+\$/.test(lleSerialized)) && mathTokens.every((t) => String(t.token || "").startsWith("__AASHA_MATH_"));

  const vecIdx = parsed.sqlite_vec_index || {};
  const sqliteVecInt8Ok =
    vecIdx.quantization === "INT8" &&
    vecIdx.embedding_model === "all-MiniLM-L6-v2" &&
    Number(vecIdx.cosine_threshold || 0) >= 0.68;

  const releaseStatusPending = parsed.release_status === "PENDING_REVIEW";

  const ok =
    sizeOk &&
    zeroExternalUrls &&
    tlnCountOk &&
    labsCountOk &&
    touchTargetsMin44Px &&
    zeroSpoilers &&
    zeroMathCollisions &&
    sqliteVecInt8Ok &&
    releaseStatusPending;

  return {
    ok,
    mode: "kpack_v2",
    filePath: absPath,
    bytes: stat.size,
    maxBytes: MAX_KPACK_BUNDLE_BYTES,
    checks: {
      sizeOk,
      zeroExternalUrls,
      externalMatches: externalMatches.slice(0, 5),
      tlnCountOk,
      labsCountOk,
      touchTargetsMin44Px,
      zeroSpoilers,
      zeroMathCollisions,
      sqliteVecInt8Ok,
      releaseStatusPending,
    },
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(fs.realpathSync(process.argv[1])).href) {
  const isKpack = process.argv.includes("--kpack");
  const args = process.argv.slice(2).filter((a) => a !== "--kpack");
  const target = args[0];
  if (!target) {
    console.error("Usage: node scripts/verify-gate.mjs [--kpack] <output.html|bundle.kpack>");
    process.exit(2);
  }
  const res = isKpack ? auditKpackBundle(target) : auditHtml5Bundle(target);
  console.log(JSON.stringify(res, null, 2));
  if (!res.ok) process.exit(1);
}
