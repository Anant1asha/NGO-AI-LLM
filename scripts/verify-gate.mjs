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
export const MAX_KPACK_BYTES = 15_728_640;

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
      gate01OfflineAssetsOk: zeroExternalUrls && hasBlobHydration,
      gate02SizeAndMemoryOk: sizeOk && memoryGuardrailsOk,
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

/**
 * GATE-03: Offline Playwright Browser & WebGL/Canvas Visual Verification.
 * Launches headless Chromium with network disabled (offline: true), checks
 * zero uncaught page/console errors, verifies canvas height > 0, and tests toggle click.
 * @param {string} htmlPath
 * @returns {Promise<{ ok: boolean, consoleErrors: string[], pageErrors: string[], canvasHeight: number, toggleClicked: boolean, error?: string }>}
 */
export async function runPlaywrightOfflineGate(htmlPath) {
  const absPath = path.resolve(htmlPath);
  if (!fs.existsSync(absPath)) {
    return { ok: false, consoleErrors: [], pageErrors: [], canvasHeight: 0, toggleClicked: false, error: "FILE_NOT_FOUND" };
  }

  let chromium;
  try {
    ({ chromium } = await import("playwright"));
  } catch {
    return {
      ok: false,
      consoleErrors: [],
      pageErrors: [],
      canvasHeight: 0,
      toggleClicked: false,
      error: "PLAYWRIGHT_NOT_INSTALLED (install playwright to run GATE-03)",
    };
  }

  const consoleErrors = [];
  const pageErrors = [];
  let browser;
  try {
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({ offline: true, viewport: { width: 1280, height: 800 } });
    const page = await context.newPage();

    page.on("pageerror", (err) => pageErrors.push(err.message || String(err)));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });

    await page.goto(pathToFileURL(absPath).href, { waitUntil: "load", timeout: 15_000 });
    await page.waitForTimeout(300);

    const canvasHeight = await page.evaluate(() => {
      const canvases = Array.from(document.querySelectorAll("canvas"));
      return canvases.reduce((maxH, el) => Math.max(maxH, el.getBoundingClientRect().height || 0), 0);
    });

    let toggleClicked = false;
    const toggle = await page.$(".aasha-lang-toggle, #aasha-lang-toggle, [data-aasha-lang-toggle]");
    if (toggle) {
      await toggle.click();
      toggleClicked = true;
    }

    const ok = pageErrors.length === 0 && consoleErrors.length === 0 && canvasHeight > 0;
    return { ok, consoleErrors, pageErrors, canvasHeight, toggleClicked };
  } catch (err) {
    return {
      ok: false,
      consoleErrors,
      pageErrors,
      canvasHeight: 0,
      toggleClicked: false,
      error: err instanceof Error ? err.message : String(err),
    };
  } finally {
    if (browser) await browser.close().catch(() => {});
  }
}

/**
 * GATE-04: Bilingual & Stage-2 Spec Diff Verification.
 * Verifies that Stage 2 bilingual JSON questions/concepts and Hindi/English toggles
 * are reflected in the compiled HTML5 bundle.
 * @param {string} htmlPath
 * @param {string} specPath
 * @returns {{ ok: boolean, specPath: string, checkedTerms: number, missingTerms: string[], hasBilingualToggle: boolean, error?: string }}
 */
export function auditBilingualSpecDiff(htmlPath, specPath) {
  const absHtml = path.resolve(htmlPath);
  const absSpec = path.resolve(specPath);
  if (!fs.existsSync(absHtml) || !fs.existsSync(absSpec)) {
    return {
      ok: false,
      specPath: absSpec,
      checkedTerms: 0,
      missingTerms: [],
      hasBilingualToggle: false,
      error: !fs.existsSync(absHtml) ? "HTML_NOT_FOUND" : "SPEC_NOT_FOUND",
    };
  }

  const html = fs.readFileSync(absHtml, "utf-8");
  const spec = JSON.parse(fs.readFileSync(absSpec, "utf-8"));
  const hasBilingualToggle = html.includes("aasha-lang-toggle");

  /** @type {string[]} */
  const expectedTerms = [];
  for (const key of ["title_en", "title_hi"]) {
    if (typeof spec[key] === "string" && spec[key].trim()) expectedTerms.push(spec[key].trim());
  }
  if (Array.isArray(spec.questions)) {
    for (const q of spec.questions.slice(0, 10)) {
      if (typeof q?.en === "string" && q.en.trim()) expectedTerms.push(q.en.trim().slice(0, 40));
      if (typeof q?.hi === "string" && q.hi.trim()) expectedTerms.push(q.hi.trim().slice(0, 40));
      if (typeof q?.question_en === "string" && q.question_en.trim()) expectedTerms.push(q.question_en.trim().slice(0, 40));
      if (typeof q?.question_hi === "string" && q.question_hi.trim()) expectedTerms.push(q.question_hi.trim().slice(0, 40));
    }
  }

  const missingTerms = expectedTerms.filter((t) => !html.includes(t));
  const ok = hasBilingualToggle && missingTerms.length === 0;
  return {
    ok,
    specPath: absSpec,
    checkedTerms: expectedTerms.length,
    missingTerms: missingTerms.slice(0, 10),
    hasBilingualToggle,
  };
}

/**
 * Run GATE-01..02 always, plus optional GATE-03 (--playwright) and GATE-04 (--spec).
 * @param {string} htmlPath
 * @param {{ playwright?: boolean, specPath?: string }} [options]
 */
export async function runFullVerificationGate(htmlPath, options = {}) {
  const base = auditHtml5Bundle(htmlPath);
  const gates = {
    "GATE-01": base.checks?.gate01OfflineAssetsOk ? "PASS" : "FAIL",
    "GATE-02": base.checks?.gate02SizeAndMemoryOk ? "PASS" : "FAIL",
  };
  let overallOk = base.ok;

  /** @type {Record<string, unknown>} */
  const result = { ...base, gates };

  if (options.playwright) {
    const g3 = await runPlaywrightOfflineGate(htmlPath);
    gates["GATE-03"] = g3.ok ? "PASS" : "FAIL";
    result.gate03Playwright = g3;
    if (!g3.ok) overallOk = false;
  }

  if (options.specPath) {
    const g4 = auditBilingualSpecDiff(htmlPath, options.specPath);
    gates["GATE-04"] = g4.ok ? "PASS" : "FAIL";
    result.gate04SpecDiff = g4;
    if (!g4.ok) overallOk = false;
  }

  result.ok = overallOk;
  return result;
}

/**
 * Audit a .kpack bundle or manifest against the v6.0.0 15 MiB ceiling and zero-external-URL policy.
 * @param {string} kpackPath
 */
export function auditKpackBundle(kpackPath) {
  const absPath = path.resolve(kpackPath);
  if (!fs.existsSync(absPath)) {
    return { ok: false, mode: "kpack", error: "FILE_NOT_FOUND", filePath: absPath, checks: {} };
  }

  const stat = fs.statSync(absPath);
  const sizeOk = stat.size > 0 && stat.size <= MAX_KPACK_BYTES;
  const raw = fs.readFileSync(absPath, "utf-8");
  const cleaned = raw
    .replace(/http:\/\/www\.w3\.org\/[0-9]{4}\/[a-zA-Z0-9_-]+/g, "")
    .replace(/https?:\/\/schemas\.openxmlformats\.org\/[^\s"'`<>)]+/g, "");
  const externalMatches = [];
  for (const pat of EXTERNAL_URL_PATTERNS) {
    const m = cleaned.match(pat);
    if (m) externalMatches.push(...m.slice(0, 5));
  }
  const zeroExternalUrls = externalMatches.length === 0;

  return {
    ok: sizeOk && zeroExternalUrls,
    mode: "kpack",
    filePath: absPath,
    sizeBytes: stat.size,
    maxBytes: MAX_KPACK_BYTES,
    checks: {
      sizeOk,
      zeroExternalUrls,
      externalMatches,
    },
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(fs.realpathSync(process.argv[1])).href) {
  const args = process.argv.slice(2);
  let target = null;
  let usePlaywright = false;
  let useKpack = false;
  let specPath = null;

  for (let i = 0; i < args.length; i += 1) {
    if (args[i] === "--playwright") usePlaywright = true;
    else if (args[i] === "--kpack") useKpack = true;
    else if (args[i] === "--spec" && args[i + 1]) {
      specPath = args[i + 1];
      i += 1;
    } else if (!args[i].startsWith("--") && !target) {
      target = args[i];
    }
  }

  if (!target) {
    console.error("Usage: node scripts/verify-gate.mjs <output.html|bundle.kpack> [--kpack] [--playwright] [--spec <stage2.json>]");
    process.exit(2);
  }

  const res = useKpack
    ? auditKpackBundle(target)
    : usePlaywright || specPath
      ? await runFullVerificationGate(target, { playwright: usePlaywright, specPath: specPath || undefined })
      : auditHtml5Bundle(target);
  console.log(JSON.stringify(res, null, 2));
  if (!res.ok) process.exit(1);
}
