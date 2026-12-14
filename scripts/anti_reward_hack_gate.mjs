import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const REPO_ROOT = process.cwd();
const MANIFEST_PATH = path.join(
  REPO_ROOT,
  "Aasha-AI",
  "aasha-student-pwa",
  "src",
  "sw_cache_manifest.json",
);
const SW_PATH = path.join(REPO_ROOT, "Aasha-AI", "aasha-student-pwa", "sw.js");

/**
 * Formats a numeric comparison between two entities cleanly so negative deltas
 * never leak into UI copy (e.g. "$34,000 less", never "$-34,000 less").
 * @param {number} primaryVal
 * @param {number} secondaryVal
 * @param {{ prefix?: string, unit?: string }} [opts]
 * @returns {{ deltaAbs: number, formattedAmount: string, relation: "more" | "less" | "equal", summaryText: string }}
 */
export function formatComparisonDelta(primaryVal, secondaryVal, opts = {}) {
  const a = Number(primaryVal);
  const b = Number(secondaryVal);
  if (!Number.isFinite(a) || !Number.isFinite(b)) {
    throw new TypeError("formatComparisonDelta requires finite numeric inputs");
  }
  const prefix = opts.prefix ?? "";
  const unit = opts.unit ?? "";
  const diff = a - b;
  const deltaAbs = Math.abs(diff);
  const formattedAmount = `${prefix}${deltaAbs.toLocaleString("en-US")}${unit}`;
  if (diff === 0) {
    return {
      deltaAbs: 0,
      formattedAmount,
      relation: "equal",
      summaryText: "the exact same amount",
    };
  }
  const relation = diff > 0 ? "more" : "less";
  return {
    deltaAbs,
    formattedAmount,
    relation,
    summaryText: `${formattedAmount} ${relation}`,
  };
}

/**
 * Audits an offline HTML5 learning/game module against Game-Anything Round-2
 * & AASHA offline-first invariants:
 *  - <= 20 MiB (20,971,520 bytes)
 *  - 0 external HTTP(S) runtime URLs in src/href
 *  - 0 negative-currency-delta grammar bugs (e.g. "$-34,000 less", "₹-500 less")
 *  - 0 unresolved {{PLACEHOLDER}} template tokens
 * @param {string} html
 * @param {string} [label]
 * @returns {{ passed: boolean, label: string, byteLength: number, violations: string[] }}
 */
export function auditHtmlRuleTextParity(html, label = "module.html") {
  const violations = [];
  const text = String(html || "");
  const byteLength = Buffer.byteLength(text, "utf8");
  if (byteLength > 20 * 1024 * 1024) {
    violations.push(`Bundle exceeds 20 MiB limit (${byteLength} bytes)`);
  }
  const extUrlMatches = text.match(/(?:src|href)\s*=\s*["']https?:\/\/[^"']+["']/gi) || [];
  if (extUrlMatches.length > 0) {
    violations.push(`External runtime URL(s) detected: ${extUrlMatches.slice(0, 3).join(", ")}`);
  }
  const negDeltaMatches = text.match(/(?:\$|₹|€|£)-\d[\d,]*(?:\.\d+)?\s+(?:less|more)\b/gi) || [];
  if (negDeltaMatches.length > 0) {
    violations.push(`Negative delta grammar bug detected: ${negDeltaMatches[0]}`);
  }
  const placeholderMatches = text.match(/\{\{[A-Z0-9_]+\}\}/g) || [];
  if (placeholderMatches.length > 0) {
    violations.push(`Unresolved template placeholder(s): ${placeholderMatches.slice(0, 3).join(", ")}`);
  }
  return {
    passed: violations.length === 0,
    label,
    byteLength,
    violations,
  };
}

/**
 * Verifies sw_cache_manifest.json on-disk SHA-256 + Merkle root to prevent
 * stale or fabricated verification logs (Anti-Reward-Hacking invariant).
 * @param {string} [manifestPath]
 * @param {string} [repoRoot]
 * @returns {{ passed: boolean, totalAssets: number, totalBytes: number, merkleRoot: string, errors: string[] }}
 */
export function verifyManifestCryptographically(manifestPath = MANIFEST_PATH, repoRoot = REPO_ROOT) {
  const errors = [];
  const raw = fs.readFileSync(manifestPath, "utf8");
  const manifest = JSON.parse(raw);
  const assets = Array.isArray(manifest.assets) ? manifest.assets : [];

  let computedBytes = 0;
  const computedSorted = [];
  for (const asset of assets) {
    const absPath = path.join(repoRoot, asset.rel_path);
    if (!fs.existsSync(absPath)) {
      errors.push(`Missing precache asset on disk: ${asset.rel_path}`);
      continue;
    }
    const buf = fs.readFileSync(absPath);
    const sha = crypto.createHash("sha256").update(buf).digest("hex");
    computedBytes += buf.length;
    if (buf.length !== asset.size_bytes) {
      errors.push(`Size mismatch for ${asset.rel_path}: manifest=${asset.size_bytes}, disk=${buf.length}`);
    }
    if (sha !== asset.sha256) {
      errors.push(`SHA-256 mismatch for ${asset.rel_path}: manifest=${asset.sha256}, disk=${sha}`);
    }
    computedSorted.push({ rel_path: asset.rel_path, sha256: sha });
  }

  computedSorted.sort((a, b) => (a.rel_path < b.rel_path ? -1 : a.rel_path > b.rel_path ? 1 : 0));
  const computedMerkle = crypto
    .createHash("sha256")
    .update(computedSorted.map((a) => a.sha256).join(""), "utf8")
    .digest("hex");

  if (manifest.total_assets !== assets.length) {
    errors.push(`total_assets mismatch: manifest=${manifest.total_assets}, actual=${assets.length}`);
  }
  if (manifest.total_precache_bytes !== computedBytes) {
    errors.push(`total_precache_bytes mismatch: manifest=${manifest.total_precache_bytes}, disk=${computedBytes}`);
  }
  if (manifest.merkle_root_sha256 !== computedMerkle) {
    errors.push(`merkle_root_sha256 mismatch: manifest=${manifest.merkle_root_sha256}, disk=${computedMerkle}`);
  }

  return {
    passed: errors.length === 0,
    totalAssets: assets.length,
    totalBytes: computedBytes,
    merkleRoot: computedMerkle,
    errors,
  };
}

/**
 * Scans core verification tests for reward-hacking bypass patterns
 * (e.g., skipped tests or forced early exits).
 * @param {string} [repoRoot]
 * @returns {{ passed: boolean, filesScanned: number, findings: string[] }}
 */
export function scanTestsForRewardHacking(repoRoot = REPO_ROOT) {
  const testsDir = path.join(repoRoot, "tests");
  const files = fs.readdirSync(testsDir).filter((f) => f.endsWith(".mjs"));
  const findings = [];
  const forbiddenPatterns = [
    { name: "test.skip / it.skip / describe.skip", re: /\b(?:test|it|describe)\.skip\s*\(/ },
  ];
  for (const file of files) {
    const content = fs.readFileSync(path.join(testsDir, file), "utf8");
    for (const pat of forbiddenPatterns) {
      if (pat.re.test(content)) {
        findings.push(`${file}: contains ${pat.name}`);
      }
    }
  }
  return {
    passed: findings.length === 0,
    filesScanned: files.length,
    findings,
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(fs.realpathSync(process.argv[1])).href) {
  const manifestCheck = verifyManifestCryptographically();
  const testScan = scanTestsForRewardHacking();
  const swText = fs.readFileSync(SW_PATH, "utf8");
  const apiRoutes = swText.match(/["']\/api\/[^"']+["']/g) || [];
  const receipt = {
    passed: manifestCheck.passed && testScan.passed && apiRoutes.length >= 10,
    timestamp_utc: new Date().toISOString(),
    manifest_merkle_root: manifestCheck.merkleRoot,
    total_assets: manifestCheck.totalAssets,
    total_precache_bytes: manifestCheck.totalBytes,
    tests_scanned: testScan.filesScanned,
    errors: [...manifestCheck.errors, ...testScan.findings],
  };
  console.log(JSON.stringify(receipt, null, 2));
  if (!receipt.passed) {
    process.exit(1);
  }
}
