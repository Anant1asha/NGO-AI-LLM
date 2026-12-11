#!/usr/bin/env node
/**
 * @file scripts/sync_workspaces.mjs
 * @description Dual-Workspace Parity Verifier & Synchronizer.
 * Compares non-ignored project files, Git branch, HEAD SHA, and .git desktop.ini hygiene
 * between primary workspace (Downloads) and secondary workspace (My Drive).
 * Pure ESM JavaScript (zero TypeScript syntax).
 */

import { execSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DEFAULT_PRIMARY = path.resolve(__dirname, '..');
const DEFAULT_SECONDARY = 'c:\\Users\\Ritik\\My Drive\\NGO AI LLM';
const EXPECTED_BRANCH = 'aios/v2-bootstrap';

const EXCLUDED_DIR_NAMES = new Set([
  '.git',
  'node_modules',
  '.venv',
  'venv',
  'env',
  '.serena_venv',
  '.pytest_cache',
  '.llm_cache',
  '.plugin_cache',
  '.scratch',
  'scratch',
  'graphify-out',
  '.worktrees',
  'AASHA_OpenSource_Codebase_Cache',
  'external_sources',
  'New_repo_web',
  'gemini-web2api',
  'dist',
  '__pycache__',
]);

const EXCLUDED_REL_PREFIXES = [
  '.serena/cache/',
  '.serena/logs/',
  'Aasha-AI/packages/memory-engine/storage/',
  'Aasha-AI/aasha-pipeline-with-master-json/work/',
  'Aasha-AI/aasha-pipeline-with-master-json/jobs/',
  'Aasha-AI/aasha-pipeline-with-master-json/test_output/',
];

const EXCLUDED_AGENTS_DIR_PREFIXES = [
  'teamwork_preview_',
  'auditor_',
  'challenger_',
  'explorer_',
  'reviewer_',
  'worker_',
  'test_writer_',
  'spec_miner_',
];

const EXCLUDED_FILENAMES = new Set([
  'desktop.ini',
  'Desktop.ini',
  'Thumbs.db',
  'ehthumbs.db',
  '.DS_Store',
  'router_usage.json',
  '.env',
  '.env.local',
  '.env.production',
]);

const EXCLUDED_REL_FILES = new Set([
  '.serena/project.local.yml',
]);

const EXCLUDED_EXTENSIONS = [
  '.tmp',
  '.bak',
  '.gdoc',
  '.gsheet',
  '.gslides',
  '.gdraw',
  '.gtable',
  '.egg-info',
];

const EXCLUDED_DB_PREFIXES = [
  'aasha_operational.db',
  'offline_sync.db',
  'aasha_local.db',
];

/**
 * Parse CLI flags.
 * @param {string[]} argv
 */
function parseArgs(argv) {
  let apply = false;
  let verify = false;
  let json = false;
  let primary = DEFAULT_PRIMARY;
  let secondary = DEFAULT_SECONDARY;

  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--apply') apply = true;
    else if (a === '--verify') verify = true;
    else if (a === '--json') json = true;
    else if (a === '--primary' && argv[i + 1]) {
      primary = path.resolve(argv[i + 1]);
      i += 1;
    } else if (a === '--secondary' && argv[i + 1]) {
      secondary = path.resolve(argv[i + 1]);
      i += 1;
    }
  }
  if (!apply && !verify) verify = true;
  return { apply, verify, json, primary, secondary };
}

/**
 * Determine if a directory or file relative POSIX path should be excluded.
 * @param {string} relPosix
 * @param {string} baseName
 * @param {boolean} isDir
 * @returns {boolean}
 */
function isExcluded(relPosix, baseName, isDir) {
  if (isDir) {
    if (EXCLUDED_DIR_NAMES.has(baseName)) return true;
    if (baseName.endsWith('.egg-info') || baseName.startsWith('.chrome_temp_')) return true;
    const withSlash = `${relPosix}/`;
    for (const prefix of EXCLUDED_REL_PREFIXES) {
      if (withSlash === prefix || withSlash.startsWith(prefix)) return true;
    }
    if (relPosix.startsWith('.agents/')) {
      const rest = relPosix.slice('.agents/'.length);
      const topAgentSubdir = rest.split('/')[0];
      if (EXCLUDED_AGENTS_DIR_PREFIXES.some((p) => topAgentSubdir.startsWith(p))) {
        return true;
      }
    }
    return false;
  }

  if (EXCLUDED_FILENAMES.has(baseName)) return true;
  if (EXCLUDED_REL_FILES.has(relPosix)) return true;
  if (EXCLUDED_EXTENSIONS.some((ext) => baseName.endsWith(ext))) return true;
  if (EXCLUDED_DB_PREFIXES.some((prefix) => baseName.startsWith(prefix))) return true;
  for (const prefix of EXCLUDED_REL_PREFIXES) {
    if (relPosix.startsWith(prefix)) return true;
  }
  return false;
}

/**
 * Recursively collect non-ignored files with their relative POSIX paths.
 * @param {string} rootDir
 * @returns {Map<string, string>} map of relPosix -> absPath
 */
function collectFiles(rootDir) {
  /** @type {Map<string, string>} */
  const files = new Map();

  /**
   * @param {string} currentDir
   * @param {string} relDirPosix
   */
  function walk(currentDir, relDirPosix) {
    const entries = fs.readdirSync(currentDir, { withFileTypes: true });
    for (const entry of entries) {
      const name = entry.name;
      const relPosix = relDirPosix ? `${relDirPosix}/${name}` : name;
      const absPath = path.join(currentDir, name);

      if (entry.isDirectory()) {
        if (!isExcluded(relPosix, name, true)) {
          walk(absPath, relPosix);
        }
      } else if (entry.isFile()) {
        if (!isExcluded(relPosix, name, false)) {
          files.set(relPosix, absPath);
        }
      }
    }
  }

  walk(rootDir, '');
  return files;
}

/**
 * Compute SHA-256 of a file.
 * @param {string} filePath
 * @returns {string}
 */
function sha256File(filePath) {
  return crypto.createHash('sha256').update(fs.readFileSync(filePath)).digest('hex');
}

/**
 * Count any desktop.ini files inside <root>/.git.
 * @param {string} rootDir
 * @returns {string[]}
 */
function findGitDesktopIni(rootDir) {
  const gitDir = path.join(rootDir, '.git');
  /** @type {string[]} */
  const hits = [];
  if (!fs.existsSync(gitDir)) return hits;

  /** @param {string} dir */
  function walkGit(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        walkGit(full);
      } else if (entry.isFile() && entry.name.toLowerCase() === 'desktop.ini') {
        hits.push(path.relative(rootDir, full).replace(/\\/g, '/'));
      }
    }
  }
  walkGit(gitDir);
  return hits;
}

/**
 * Query Git branch and HEAD SHA for a workspace.
 * @param {string} rootDir
 * @returns {{ branch: string, headSha: string, error: string | null }}
 */
function getGitState(rootDir) {
  try {
    const branch = execSync('git rev-parse --abbrev-ref HEAD', {
      cwd: rootDir,
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'pipe'],
    }).trim();
    const headSha = execSync('git rev-parse HEAD', {
      cwd: rootDir,
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'pipe'],
    }).trim();
    return { branch, headSha, error: null };
  } catch (err) {
    return { branch: '', headSha: '', error: err instanceof Error ? err.message : String(err) };
  }
}

/**
 * Remove empty directories recursively under targetDir (excluding ignored roots).
 * @param {string} dirPath
 * @param {string} relDirPosix
 * @returns {boolean} true if directory was removed
 */
function pruneEmptyDirs(dirPath, relDirPosix) {
  if (!fs.existsSync(dirPath)) return false;
  const entries = fs.readdirSync(dirPath, { withFileTypes: true });
  for (const entry of entries) {
    if (entry.isDirectory()) {
      const relChild = relDirPosix ? `${relDirPosix}/${entry.name}` : entry.name;
      if (!isExcluded(relChild, entry.name, true)) {
        pruneEmptyDirs(path.join(dirPath, entry.name), relChild);
      }
    }
  }
  if (relDirPosix && fs.readdirSync(dirPath).length === 0) {
    fs.rmdirSync(dirPath);
    return true;
  }
  return false;
}

function main() {
  const opts = parseArgs(process.argv.slice(2));

  if (!fs.existsSync(opts.primary)) {
    console.error(`❌ Primary workspace not found: ${opts.primary}`);
    process.exit(1);
  }
  if (!fs.existsSync(opts.secondary)) {
    console.error(`❌ Secondary workspace not found: ${opts.secondary}`);
    process.exit(1);
  }

  const primaryFiles = collectFiles(opts.primary);
  let secondaryFiles = collectFiles(opts.secondary);

  /** @type {string[]} */
  const missingInSecondary = [];
  /** @type {string[]} */
  const modifiedBetween = [];
  /** @type {string[]} */
  const extraInSecondary = [];

  for (const [rel, pAbs] of primaryFiles.entries()) {
    const sAbs = secondaryFiles.get(rel);
    if (!sAbs) {
      missingInSecondary.push(rel);
    } else if (sha256File(pAbs) !== sha256File(sAbs)) {
      modifiedBetween.push(rel);
    }
  }
  for (const rel of secondaryFiles.keys()) {
    if (!primaryFiles.has(rel)) {
      extraInSecondary.push(rel);
    }
  }

  let appliedCopies = 0;
  let appliedDeletes = 0;
  let appliedGitDesktopIniPurges = 0;

  if (opts.apply) {
    for (const rel of [...missingInSecondary, ...modifiedBetween]) {
      const src = primaryFiles.get(rel);
      const dst = path.join(opts.secondary, ...rel.split('/'));
      fs.mkdirSync(path.dirname(dst), { recursive: true });
      fs.copyFileSync(src, dst);
      appliedCopies += 1;
    }
    for (const rel of extraInSecondary) {
      const dst = path.join(opts.secondary, ...rel.split('/'));
      if (fs.existsSync(dst)) {
        fs.unlinkSync(dst);
        appliedDeletes += 1;
      }
    }
    pruneEmptyDirs(opts.secondary, '');

    for (const rootDir of [opts.primary, opts.secondary]) {
      for (const relIni of findGitDesktopIni(rootDir)) {
        const iniPath = path.join(rootDir, ...relIni.split('/'));
        if (fs.existsSync(iniPath)) {
          fs.unlinkSync(iniPath);
          appliedGitDesktopIniPurges += 1;
        }
      }
    }

    // Recompute diff after --apply
    secondaryFiles = collectFiles(opts.secondary);
    missingInSecondary.length = 0;
    modifiedBetween.length = 0;
    extraInSecondary.length = 0;

    for (const [rel, pAbs] of primaryFiles.entries()) {
      const sAbs = secondaryFiles.get(rel);
      if (!sAbs) {
        missingInSecondary.push(rel);
      } else if (sha256File(pAbs) !== sha256File(sAbs)) {
        modifiedBetween.push(rel);
      }
    }
    for (const rel of secondaryFiles.keys()) {
      if (!primaryFiles.has(rel)) {
        extraInSecondary.push(rel);
      }
    }
  }

  const primaryGitDesktopIni = findGitDesktopIni(opts.primary);
  const secondaryGitDesktopIni = findGitDesktopIni(opts.secondary);
  const primaryGit = getGitState(opts.primary);
  const secondaryGit = getGitState(opts.secondary);

  const errors = [];
  if (primaryGitDesktopIni.length > 0) {
    errors.push(`Primary .git contains ${primaryGitDesktopIni.length} desktop.ini file(s)`);
  }
  if (secondaryGitDesktopIni.length > 0) {
    errors.push(`Secondary .git contains ${secondaryGitDesktopIni.length} desktop.ini file(s)`);
  }
  if (primaryGit.error) {
    errors.push(`Primary git error: ${primaryGit.error}`);
  } else if (primaryGit.branch !== EXPECTED_BRANCH) {
    errors.push(`Primary branch is "${primaryGit.branch}", expected "${EXPECTED_BRANCH}"`);
  }
  if (secondaryGit.error) {
    errors.push(`Secondary git error: ${secondaryGit.error}`);
  } else if (secondaryGit.branch !== EXPECTED_BRANCH) {
    errors.push(`Secondary branch is "${secondaryGit.branch}", expected "${EXPECTED_BRANCH}"`);
  }
  if (!primaryGit.error && !secondaryGit.error && primaryGit.headSha !== secondaryGit.headSha) {
    errors.push(`HEAD SHA mismatch: primary=${primaryGit.headSha} != secondary=${secondaryGit.headSha}`);
  }
  if (missingInSecondary.length > 0) {
    errors.push(`${missingInSecondary.length} file(s) missing in secondary`);
  }
  if (modifiedBetween.length > 0) {
    errors.push(`${modifiedBetween.length} file(s) differ in content between primary and secondary`);
  }
  if (extraInSecondary.length > 0) {
    errors.push(`${extraInSecondary.length} extra non-ignored file(s) in secondary`);
  }

  const passed = errors.length === 0;
  const result = {
    passed,
    mode: opts.apply ? 'apply+verify' : 'verify',
    primary: opts.primary,
    secondary: opts.secondary,
    primary_file_count: primaryFiles.size,
    secondary_file_count: secondaryFiles.size,
    applied_copies: appliedCopies,
    applied_deletes: appliedDeletes,
    git_primary: primaryGit,
    git_secondary: secondaryGit,
    primary_git_desktop_ini_count: primaryGitDesktopIni.length,
    secondary_git_desktop_ini_count: secondaryGitDesktopIni.length,
    missing_in_secondary: missingInSecondary,
    modified_between: modifiedBetween,
    extra_in_secondary: extraInSecondary,
    errors,
  };

  if (opts.json) {
    console.log(JSON.stringify(result, null, 2));
    process.exit(passed ? 0 : 1);
  }

  if (opts.apply) {
    console.log(
      `[sync_workspaces] Applied: copied=${appliedCopies}, deleted=${appliedDeletes}, git_desktop_ini_purged=${appliedGitDesktopIniPurges}`
    );
  }
  if (!passed) {
    console.error(`❌ [sync_workspaces] FAILED (${errors.length} issue(s)):`);
    for (const err of errors) console.error(`  - ${err}`);
    if (missingInSecondary.length > 0) {
      console.error(`  Missing in secondary (first 20): ${missingInSecondary.slice(0, 20).join(', ')}`);
    }
    if (modifiedBetween.length > 0) {
      console.error(`  Modified between (first 20): ${modifiedBetween.slice(0, 20).join(', ')}`);
    }
    if (extraInSecondary.length > 0) {
      console.error(`  Extra in secondary (first 20): ${extraInSecondary.slice(0, 20).join(', ')}`);
    }
    process.exit(1);
  }

  console.log(
    `✅ [sync_workspaces] PASSED: 0 drift across ${primaryFiles.size} non-ignored files, branch=${primaryGit.branch}, HEAD=${primaryGit.headSha.slice(0, 8)}, 0 .git desktop.ini artifacts.`
  );
  process.exit(0);
}

main();
