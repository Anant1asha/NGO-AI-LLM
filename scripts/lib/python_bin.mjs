import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_REPO_ROOT = path.resolve(__dirname, '..', '..');

let cachedPythonBin = null;

function isRunnablePython(bin) {
  if (!bin) return false;
  try {
    const res = spawnSync(bin, ['-c', 'import sys; sys.exit(0)'], {
      stdio: 'ignore',
      windowsHide: true,
      timeout: 5000,
    });
    return !res.error && res.status === 0;
  } catch {
    return false;
  }
}

/**
 * Resolves the repository Python interpreter deterministically without triggering
 * the Windows Store python3 alias (exit code 9009) or unrelated external venvs.
 * Order: process.env.PYTHON_BIN -> repo .venv -> python3 -> python.
 * @param {string} [repoRoot=DEFAULT_REPO_ROOT]
 * @returns {string}
 */
export function resolvePythonBin(repoRoot = DEFAULT_REPO_ROOT) {
  const envBin = String(process.env.PYTHON_BIN || '').trim();
  if (envBin) {
    return envBin;
  }

  if (repoRoot === DEFAULT_REPO_ROOT && cachedPythonBin && fs.existsSync(cachedPythonBin)) {
    return cachedPythonBin;
  }

  const root = path.resolve(repoRoot || DEFAULT_REPO_ROOT);
  const venvCandidates = process.platform === 'win32'
    ? [
        path.join(root, '.venv', 'Scripts', 'python.exe'),
        path.join(root, '.venv', 'bin', 'python'),
      ]
    : [
        path.join(root, '.venv', 'bin', 'python'),
        path.join(root, '.venv', 'Scripts', 'python.exe'),
      ];

  for (const candidate of venvCandidates) {
    if (fs.existsSync(candidate)) {
      if (root === DEFAULT_REPO_ROOT) cachedPythonBin = candidate;
      return candidate;
    }
  }

  for (const cmd of ['python3', 'python']) {
    if (isRunnablePython(cmd)) {
      return cmd;
    }
  }

  return process.platform === 'win32' ? 'python' : 'python3';
}
