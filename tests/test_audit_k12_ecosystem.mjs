import fs from 'node:fs';
import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { auditK12Ecosystem } from '../scripts/audit_k12_ecosystem.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const res = await auditK12Ecosystem(repoRoot);

assert.equal(res.passed, true, `K-12 ecosystem audit failed: ${JSON.stringify(res.failures)}`);
assert.equal(res.chaptersChecked, 28, `Expected 28 chapters checked, got ${res.chaptersChecked}`);
assert.equal(res.swRoutesChecked, 37, `Expected 37 SW routes checked, got ${res.swRoutesChecked}`);
assert.equal(res.swAssetsChecked, 54, `Expected 54 SW assets checked, got ${res.swAssetsChecked}`);

const loopSrc = fs.readFileSync(path.join(repoRoot, 'scripts/aasha_continuous_loop.mjs'), 'utf-8');
assert.ok(loopSrc.includes('scripts/audit_k12_ecosystem.mjs'), 'Loop must run audit_k12_ecosystem.mjs');
assert.ok(loopSrc.includes('perseus_widget_engine.py'), 'Loop must run perseus_widget_engine.py');
console.log(
  `✅ K-12 ECOSYSTEM AUDIT PASSED (${res.chaptersChecked} chapters, ${res.swAssetsChecked} SW assets, Merkle=${res.merkleRoot?.slice(0, 16)}...)`
);
