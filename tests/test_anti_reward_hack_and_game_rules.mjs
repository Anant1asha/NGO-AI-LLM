import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import {
  auditHtmlRuleTextParity,
  formatComparisonDelta,
  scanTestsForRewardHacking,
  verifyManifestCryptographically,
} from "../scripts/anti_reward_hack_gate.mjs";

// 1. Live manifest cryptographic verification (Anti-Reward-Hacking)
const liveManifest = verifyManifestCryptographically();
assert.equal(liveManifest.passed, true, `Live manifest failed: ${liveManifest.errors.join("; ")}`);
assert.ok(liveManifest.totalAssets >= 57, `Expected >= 57 SW assets, got ${liveManifest.totalAssets}`);

// 2. Tamper detection test: fake SHA-256 log in manifest MUST fail
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "aasha-arh-"));
try {
  const fakeAssetPath = path.join(tmpDir, "demo.js");
  fs.writeFileSync(fakeAssetPath, "console.log('real');\n", "utf8");
  const fakeManifestPath = path.join(tmpDir, "sw_cache_manifest.json");
  fs.writeFileSync(
    fakeManifestPath,
    JSON.stringify({
      total_assets: 1,
      total_precache_bytes: 20,
      merkle_root_sha256: "0".repeat(64),
      assets: [
        {
          rel_path: "demo.js",
          size_bytes: 20,
          sha256: "f".repeat(64),
        },
      ],
    }),
    "utf8",
  );
  const tampered = verifyManifestCryptographically(fakeManifestPath, tmpDir);
  assert.equal(tampered.passed, false, "Tampered manifest must be rejected");
  assert.ok(tampered.errors.some((e) => e.includes("SHA-256 mismatch")));
} finally {
  fs.rmSync(tmpDir, { recursive: true, force: true });
}

// 3. Test suite reward-hacking scan
const testScan = scanTestsForRewardHacking();
assert.equal(testScan.passed, true, `Reward-hacking pattern found: ${testScan.findings.join("; ")}`);

// 4. Game-Anything Round-2 comparison delta formatting (never "$-34,000 less")
const lessCase = formatComparisonDelta(86000, 120000, { prefix: "$" });
assert.equal(lessCase.relation, "less");
assert.equal(lessCase.summaryText, "$34,000 less");
assert.ok(!lessCase.summaryText.includes("$-"));

const moreCase = formatComparisonDelta(120000, 86000, { prefix: "₹" });
assert.equal(moreCase.relation, "more");
assert.equal(moreCase.summaryText, "₹34,000 more");

const equalCase = formatComparisonDelta(5000, 5000, { prefix: "$" });
assert.equal(equalCase.relation, "equal");

// 5. Game-Anything Round-2 HTML rule-to-text & offline parity audit
const badHtml = `<html><body><script src="https://cdn.example.com/a.js"></script><p>Early Bird deposited $-34,000 less</p>{{UNRESOLVED}}</body></html>`;
const badAudit = auditHtmlRuleTextParity(badHtml, "bad.html");
assert.equal(badAudit.passed, false);
assert.equal(badAudit.violations.length, 3);

const copilotHtmlPath = path.join(
  process.cwd(),
  "Aasha-AI",
  "aasha-pipeline-with-master-json",
  "output",
  "g4_teacher_copilot",
  "Teacher_Facilitator_CoPilot_v5.html",
);
const copilotHtml = fs.readFileSync(copilotHtmlPath, "utf8");
const copilotAudit = auditHtmlRuleTextParity(copilotHtml, "Teacher_Facilitator_CoPilot_v5.html");
assert.equal(copilotAudit.passed, true, `Teacher CoPilot parity failed: ${copilotAudit.violations.join("; ")}`);

console.log(
  `✅ Anti-Reward-Hacking & Game-Anything Rule Parity Gate PASSED (${liveManifest.totalAssets} assets verified, ${testScan.filesScanned} test files clean).`,
);
