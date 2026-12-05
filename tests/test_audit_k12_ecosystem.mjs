import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { auditK12Ecosystem } from '../scripts/audit_k12_ecosystem.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const res = await auditK12Ecosystem(repoRoot);

assert.equal(res.passed, true, `K-12 ecosystem audit failed: ${JSON.stringify(res.failures)}`);
assert.equal(res.chaptersChecked, 24, `Expected 24 chapters checked, got ${res.chaptersChecked}`);
assert.equal(res.swAssetsChecked, 54, `Expected 54 SW assets checked, got ${res.swAssetsChecked}`);

console.log(
  `✅ K-12 ECOSYSTEM AUDIT PASSED (${res.chaptersChecked} chapters, ${res.swAssetsChecked} SW assets, Merkle=${res.merkleRoot?.slice(0, 16)}...)`
);
