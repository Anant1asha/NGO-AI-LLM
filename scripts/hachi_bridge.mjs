/**
 * @file scripts/hachi_bridge.mjs
 * @description Node.js Bridge for Hachi ObjectGraph (.og) engine and multi-agent delegation.
 * Enforces 100% pure ECMAScript ESM JavaScript. Zero TypeScript syntax.
 */

import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const projectRoot = path.resolve(__dirname, '..');
const venvPythonExe = path.join(projectRoot, 'packages', 'hachi', '.venv', 'Scripts', 'python.exe');
const pythonExe = fs.existsSync(venvPythonExe) ? venvPythonExe : 'python';
const hachiSrc = path.join(projectRoot, 'packages', 'hachi', 'src');
const rolesDir = path.join(hachiSrc, 'hachi', 'default_skills', 'roles');

/**
 * Parse ::meta block from a .og file without Python dependencies
 * @param {string} filePath
 * @returns {{ role: string, title: string, domain: string, tools: string[], file: string }}
 */
function parseOgRoleMeta(filePath) {
  const content = fs.readFileSync(filePath, 'utf-8');
  const lines = content.split(/\r?\n/);
  const meta = { title: path.basename(filePath, '.og'), domain: '', tools: [] };
  let inMeta = false;
  for (const raw of lines) {
    const line = raw.trim();
    if (line === '::meta') {
      inMeta = true;
      continue;
    }
    if (inMeta && line.startsWith('::')) break;
    if (!inMeta || !line || line.startsWith('#')) continue;
    const sep = line.indexOf(':');
    if (sep === -1) continue;
    const key = line.slice(0, sep).trim();
    const val = line.slice(sep + 1).trim();
    if (key === 'title') meta.title = val;
    else if (key === 'domain') meta.domain = val;
    else if (key === 'tools') meta.tools = val.split('|').map((t) => t.trim()).filter(Boolean);
  }
  return {
    role: path.basename(filePath, '.og'),
    title: meta.title,
    domain: meta.domain,
    tools: meta.tools,
    file: filePath,
  };
}

/**
 * Executes a Hachi command via python in packages/hachi/.venv
 * @param {string[]} pyArgs - Python command arguments
 * @returns {{ stdout: string, stderr: string, status: number }}
 */
export function runHachiPython(pyArgs) {
  const result = spawnSync(pythonExe, pyArgs, {
    cwd: projectRoot,
    env: {
      ...process.env,
      PYTHONPATH: hachiSrc,
    },
    encoding: 'utf-8',
    windowsHide: true,
  });

  return {
    stdout: result.stdout || '',
    stderr: result.stderr || (result.error ? result.error.message : ''),
    status: result.status ?? 1,
  };
}

/**
 * Search Hachi ObjectGraph skills
 * @param {string} query
 * @returns {object}
 */
export function searchSkills(query) {
  const pyCode = `
import sys, json
sys.path.insert(0, r'${hachiSrc}')
from hachi.mcp_server import hachi_search_skills
print(hachi_search_skills(${JSON.stringify(query)}))
`;
  const res = runHachiPython(['-c', pyCode]);
  try {
    return JSON.parse(res.stdout);
  } catch {
    return { status: 'error', output: res.stdout, error: res.stderr };
  }
}

/**
 * Peek skill dense view and token estimate (~30 tokens)
 * @param {string[]} names
 * @returns {object}
 */
export function peekSkill(names) {
  const pyCode = `
import sys, json
sys.path.insert(0, r'${hachiSrc}')
from hachi.mcp_server import hachi_peek_skill
print(hachi_peek_skill(${JSON.stringify(names)}))
`;
  const res = runHachiPython(['-c', pyCode]);
  try {
    return JSON.parse(res.stdout);
  } catch {
    return { status: 'error', output: res.stdout, error: res.stderr };
  }
}

/**
 * Load skill nodes/blocks
 * @param {string} name
 * @param {string[]|null} [blocks=null]
 * @returns {string}
 */
export function loadSkill(name, blocks = null) {
  const pyCode = `
import sys
sys.path.insert(0, r'${hachiSrc}')
from hachi.mcp_server import hachi_load_skill
print(hachi_load_skill(${JSON.stringify(name)}, ${blocks ? JSON.stringify(blocks) : 'None'}))
`;
  const res = runHachiPython(['-c', pyCode]);
  return res.stdout || res.stderr;
}

/**
 * List subagent roles
 * @returns {object}
 */
export function listRoles() {
  const pyCode = `
import sys, json
sys.path.insert(0, r'${hachiSrc}')
from hachi.mcp_server import hachi_list_roles
print(hachi_list_roles())
`;
  const res = runHachiPython(['-c', pyCode]);
  try {
    return JSON.parse(res.stdout);
  } catch {
    if (fs.existsSync(rolesDir)) {
      const files = fs.readdirSync(rolesDir).filter((f) => f.endsWith('.og')).sort();
      const roles = files.map((f) => parseOgRoleMeta(path.join(rolesDir, f)));
      return { roles_count: roles.length, source: 'node-fallback', roles };
    }
    return { status: 'error', output: res.stdout, error: res.stderr };
  }
}

/**
 * Run Hachi Doctor diagnostic report
 * @returns {object}
 */
export function doctor() {
  const pyCode = `
import sys, json
sys.path.insert(0, r'${hachiSrc}')
from hachi.mcp_server import hachi_doctor
print(hachi_doctor())
`;
  const res = runHachiPython(['-c', pyCode]);
  try {
    return JSON.parse(res.stdout);
  } catch {
    return { status: 'error', output: res.stdout, error: res.stderr };
  }
}

// CLI Execution Support
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const command = process.argv[2] || 'doctor';
  if (command === 'doctor') {
    console.log(JSON.stringify(doctor(), null, 2));
  } else if (command === 'roles') {
    console.log(JSON.stringify(listRoles(), null, 2));
  } else if (command === 'search') {
    const q = process.argv.slice(3).join(' ') || 'coder';
    console.log(JSON.stringify(searchSkills(q), null, 2));
  } else if (command === 'peek') {
    const names = process.argv.slice(3);
    console.log(JSON.stringify(peekSkill(names.length ? names : ['coder:execution-protocol']), null, 2));
  } else if (command === 'load') {
    const name = process.argv[3] || 'coder:execution-protocol';
    console.log(loadSkill(name));
  } else {
    console.log(`Unknown command: ${command}. Use: doctor | roles | search <q> | peek <name> | load <name>`);
  }
}
