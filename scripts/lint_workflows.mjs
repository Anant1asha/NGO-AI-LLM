import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const errors = [];
const bridgePath = path.join(repoRoot, 'scripts/sync_local_windows_ide_bridge.ps1');
if (!fs.existsSync(bridgePath)) {
  errors.push('Missing scripts/sync_local_windows_ide_bridge.ps1');
} else {
  const txt = fs.readFileSync(bridgePath, 'utf-8');
  if (/aios\/v2-bootstrap:main/.test(txt)) {
    errors.push('Forbidden push target aios/v2-bootstrap:main found in sync_local_windows_ide_bridge.ps1 (NGO-AI-LLM trunk is master)');
  }
  if (!txt.includes('H:\\Other computers\\My Laptop\\NGO AI LLM')) {
    errors.push('sync_local_windows_ide_bridge.ps1 must reference H:\\Other computers\\My Laptop\\NGO AI LLM');
  }
}

const composePath = path.join(repoRoot, 'docker-compose.yml');
const prodComposePath = path.join(repoRoot, 'docker-compose.production.yml');
for (const p of [composePath, prodComposePath]) {
  if (!fs.existsSync(p)) {
    errors.push(`Missing ${path.relative(repoRoot, p)}`);
  }
}

if (errors.length > 0) {
  console.error('[lint_workflows] Workflow lint failed:', errors);
  process.exit(1);
}

console.log('✅ [lint_workflows] Clean: bridge script & docker-compose workflow contracts verified.');
