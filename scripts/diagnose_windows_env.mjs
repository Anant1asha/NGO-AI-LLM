#!/usr/bin/env node
/**
 * Diagnoses Windows environment & Git/Sandbox readiness for AASHA AIOS.
 * Pure ESM JavaScript (Node >= 20).
 */
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const repoRoot = path.resolve(__dirname, '..');

function safeExec(cmd) {
  try {
    return execSync(cmd, { cwd: repoRoot, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
  } catch (err) {
    return `ERROR: ${err.message.split('\n')[0]}`;
  }
}

const pathVal = process.env.PATH || '';
const envBlockBytes = Object.entries(process.env).reduce(
  (acc, [k, v]) => acc + k.length + (v ? v.length : 0) + 2,
  0
);
const isGoogleDrive = repoRoot.toLowerCase().includes('my drive');

console.log('=== AASHA Windows Environment & Sandbox Diagnostic ===');
console.log(`Repo Root       : ${repoRoot}`);
console.log(`Google Drive FS : ${isGoogleDrive ? 'YES (exebox sandbox may fail with CreateProcessSecurityEnvironment)' : 'NO'}`);
console.log(`Node Version    : ${process.version}`);
console.log(`PATH Length     : ${pathVal.length} chars (${pathVal.split(';').filter(Boolean).length} entries)`);
console.log(`Env Block Size  : ${envBlockBytes} chars`);
console.log(`git core.longpaths : ${safeExec('git config --get core.longpaths')}`);
console.log(`git branch      : ${safeExec('git status -sb')}`);

const gitDir = path.join(repoRoot, '.git');
let desktopIniCount = 0;
if (fs.existsSync(gitDir)) {
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name.toLowerCase() === 'desktop.ini') desktopIniCount++;
    }
  };
  walk(gitDir);
}
console.log(`.git desktop.ini: ${desktopIniCount}`);
