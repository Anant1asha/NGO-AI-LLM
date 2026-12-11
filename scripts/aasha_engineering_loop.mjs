#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { resolvePythonBin } from './lib/python_bin.mjs';

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.resolve(scriptDir, '..');
const args = process.argv.slice(2);
if (args.includes('--help') || args.includes('-h')) {
  console.log('Usage: node scripts/aasha_engineering_loop.mjs --task <task.json> [--root <repo>]');
  console.log('Runs only declared file writes and validation commands. No Git, roadmap, or report mutations.');
  process.exit(0);
}
const taskIndex = args.indexOf('--task');
if (taskIndex < 0 || !args[taskIndex + 1]) {
  console.error('A task specification is required: --task <task.json>.');
  process.exit(2);
}
const rootIndex = args.indexOf('--root');
const taskRoot = rootIndex >= 0 && args[rootIndex + 1]
  ? path.resolve(args[rootIndex + 1])
  : projectRoot;
const taskPath = path.resolve(args[taskIndex + 1]);
const executable = resolvePythonBin(projectRoot);
const result = spawnSync(executable, [
  path.join(projectRoot, 'scripts', 'run_engineering_task.py'),
  taskPath,
  '--root', taskRoot
], { cwd: projectRoot, encoding: 'utf8', stdio: 'inherit' });
if (result.error) {
  console.error(`Unable to start Python task runner: ${result.error.message}`);
  process.exit(2);
}
process.exit(result.status ?? 1);
