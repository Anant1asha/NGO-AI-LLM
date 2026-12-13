#!/usr/bin/env node
/**
 * @file scripts/reconcile_planning_ssot.mjs
 * @description Deterministic Persistent Planning SSOT Reconciliation Gate.
 * Validates docs/planning/PROGRESS_LEDGER.json and docs/planning/ACTIVE_PLAN.md,
 * verifies 100% of deliverable_paths[] and verification_commands[] on disk,
 * checks .serena/memories/active_chunk_context.md and Git history binding.
 * Pure ESM JavaScript (zero TypeScript syntax).
 */

import { execFileSync, execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const repoRoot = path.resolve(__dirname, '..');

const LEDGER_REL = 'docs/planning/PROGRESS_LEDGER.json';
const PLAN_REL = 'docs/planning/ACTIVE_PLAN.md';
const SERENA_CONTEXT_REL = '.serena/memories/active_chunk_context.md';

const VALID_STATUSES = new Set(['NOT_STARTED', 'IN_PROGRESS', 'BLOCKED', 'VERIFIED']);
const REQUIRED_MILESTONES = ['M1', 'M2', 'M3', 'M4'];

const args = process.argv.slice(2);
const syncMode = args.includes('--sync');
const jsonMode = args.includes('--json');

/**
 * Run a git command inside repoRoot.
 * @param {string} cmd
 * @returns {{ ok: boolean, stdout: string }}
 */
function runGit(cmd) {
  try {
    const stdout = execSync(cmd, {
      cwd: repoRoot,
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'pipe'],
    }).trim();
    return { ok: true, stdout };
  } catch (err) {
    return { ok: false, stdout: '' };
  }
}

/**
 * Check whether a verification command resolves to valid package.json scripts or files on disk.
 * @param {string} cmdStr
 * @param {Record<string, string>} rootScripts
 * @returns {string[]}
 */
function validateVerificationCommand(cmdStr, rootScripts) {
  const errs = [];
  const trimmed = String(cmdStr || '').trim();
  if (!trimmed) {
    errs.push('Empty verification command string');
    return errs;
  }

  // Split chained commands on && or ;
  const segments = trimmed.split(/\s*(?:&&|;)\s*/).filter(Boolean);
  for (const seg of segments) {
    // Handle `cd <dir>` prefix inside a segment
    if (/^cd\s+/i.test(seg)) {
      const targetDir = seg.replace(/^cd\s+/i, '').trim().replace(/^["']|["']$/g, '');
      if (!fs.existsSync(path.join(repoRoot, targetDir))) {
        errs.push(`Directory in command not found: ${targetDir} (${trimmed})`);
      }
      continue;
    }

    const npmRunMatch = seg.match(/^npm\s+run\s+([A-Za-z0-9:_-]+)/);
    if (npmRunMatch) {
      const scriptName = npmRunMatch[1];
      if (!Object.prototype.hasOwnProperty.call(rootScripts, scriptName)) {
        errs.push(`Root package.json missing script "${scriptName}" referenced by "${trimmed}"`);
      }
      continue;
    }

    const npmPrefixMatch = seg.match(/^npm\s+--prefix\s+([^\s]+)\s+(?:run\s+([A-Za-z0-9:_-]+)|test\b)/);
    if (npmPrefixMatch) {
      const prefixDir = npmPrefixMatch[1];
      const scriptName = npmPrefixMatch[2] || 'test';
      const pkgPath = path.join(repoRoot, prefixDir, 'package.json');
      if (!fs.existsSync(pkgPath)) {
        errs.push(`Subpackage package.json missing for "${trimmed}": ${prefixDir}/package.json`);
      } else {
        try {
          const subPkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8'));
          if (!subPkg.scripts || !Object.prototype.hasOwnProperty.call(subPkg.scripts, scriptName)) {
            errs.push(`${prefixDir}/package.json missing script "${scriptName}" referenced by "${trimmed}"`);
          }
        } catch {
          errs.push(`Invalid JSON in ${prefixDir}/package.json`);
        }
      }
      continue;
    }

    const tokens = seg.match(/(?:[^\s"']+|"[^"]*"|'[^']*')+/g) || [];
    if (tokens.length === 0) continue;
    const exe = tokens[0].replace(/^["']|["']$/g, '');

    if (exe === 'node' || exe === 'tsx') {
      let scriptToken = null;
      for (let i = 1; i < tokens.length; i += 1) {
        const tok = tokens[i].replace(/^["']|["']$/g, '');
        if (tok === '--loader' || tok === '--import' || tok === '-r') {
          const loaderArg = (tokens[i + 1] || '').replace(/^["']|["']$/g, '');
          if (loaderArg && !fs.existsSync(path.join(repoRoot, loaderArg))) {
            errs.push(`Loader script not found on disk: ${loaderArg} (${trimmed})`);
          }
          i += 1;
          continue;
        }
        if (tok.startsWith('-')) continue;
        scriptToken = tok;
        break;
      }
      if (!scriptToken || !fs.existsSync(path.join(repoRoot, scriptToken))) {
        errs.push(`Script file not found on disk: ${scriptToken || '<missing>'} (${trimmed})`);
      }
      continue;
    }

    if (exe === 'npx') {
      const toolIdx = tokens.findIndex((t, idx) => idx > 0 && !t.startsWith('-'));
      if (toolIdx > -1) {
        const fileToken = tokens.slice(toolIdx + 1).find((t) => !t.startsWith('-'));
        if (fileToken) {
          const cleaned = fileToken.replace(/^["']|["']$/g, '');
          if (/\.(ts|tsx|js|mjs|cjs)$/i.test(cleaned) && !fs.existsSync(path.join(repoRoot, cleaned))) {
            errs.push(`Script file not found on disk: ${cleaned} (${trimmed})`);
          }
        }
      }
      continue;
    }

    if (/python/i.test(exe)) {
      for (let i = 1; i < tokens.length; i += 1) {
        const tok = tokens[i].replace(/^["']|["']$/g, '').split('::')[0];
        if (tok.startsWith('-')) {
          if (tok === '-m') i += 1;
          continue;
        }
        if (/\.py$/i.test(tok) && !fs.existsSync(path.join(repoRoot, tok))) {
          errs.push(`Python file not found on disk: ${tok} (${trimmed})`);
        }
      }
    }
  }

  return errs;
}

/**
 * Parse Active Milestone and milestone table statuses from ACTIVE_PLAN.md.
 * @param {string} md
 * @returns {{ activeMilestone: string | null, statuses: Map<string, string> }}
 */
function parseActivePlan(md) {
  let activeMilestone = null;
  const activeMatch = md.match(/^\s*[-*]\s*\*\*Active Milestone\*\*:\s*`?([A-Za-z0-9_-]+)`?/im);
  if (activeMatch) {
    activeMilestone = activeMatch[1].trim();
  }

  /** @type {Map<string, string>} */
  const statuses = new Map();
  const lines = md.split(/\r?\n/);
  for (const line of lines) {
    const rowMatch = line.match(/^\|\s*\*?\*?(M\d+)\*?\*?\s*\|[^|]+\|\s*`?([A-Z_]+)`?\s*\|/);
    if (rowMatch) {
      statuses.set(rowMatch[1].trim(), rowMatch[2].trim());
    }
  }
  return { activeMilestone, statuses };
}

/**
 * Sync PROGRESS_LEDGER.json metadata and .serena/memories/active_chunk_context.md ONLY.
 * Never modifies docs/archive/state/PC_ANTIGRAVITY_STATE.json.
 * @param {Record<string, any>} ledger
 */
function syncSsot(ledger) {
  const branchRes = runGit('git rev-parse --abbrev-ref HEAD');
  const headRes = runGit('git rev-parse HEAD');
  if (!branchRes.ok || !headRes.ok) {
    throw new Error('Failed to query current git branch/HEAD during --sync');
  }
  const nowUtc = new Date().toISOString().replace(/\.\d{3}Z$/, 'Z');
  ledger.git_branch = branchRes.stdout;
  ledger.git_head_sha = headRes.stdout;
  ledger.updated_at_utc = nowUtc;

  const ledgerPath = path.join(repoRoot, LEDGER_REL);
  fs.writeFileSync(ledgerPath, JSON.stringify(ledger, null, 2) + '\n', 'utf-8');

  const activeMs = Array.isArray(ledger.milestones)
    ? ledger.milestones.find((m) => m.id === ledger.active_milestone)
    : null;
  const verifiedMilestones = Array.isArray(ledger.milestones)
    ? ledger.milestones.filter((m) => m.status === 'VERIFIED').map((m) => m.id).join(', ')
    : '';

  const serenaContent = [
    '# Active AASHA V3 Unified IDE-Cloud Context (SSOT Auto-Synced)',
    '- **Task ID**: `AASHA-ARGON-SUPERADMIN-AUTONOMOUS-BUILDER-V3`',
    '- **Planning SSOT**: `docs/planning/ACTIVE_PLAN.md` & `docs/planning/PROGRESS_LEDGER.json`',
    `- **Active Milestone**: \`${ledger.active_milestone}\` (${activeMs ? activeMs.title : 'Unknown'} — \`${activeMs ? activeMs.status : 'UNKNOWN'}\`)`,
    `- **Verified Milestones**: \`${verifiedMilestones || 'None'}\``,
    `- **Git Branch & Commit**: \`${ledger.git_branch}\` @ \`${ledger.git_head_sha}\``,
    `- **Last Reconciled UTC**: \`${nowUtc}\``,
    '- **Retired Cursors**: `docs/archive/state/PC_ANTIGRAVITY_STATE.json` (read-only historical archive)',
  ].join('\n') + '\n';

  const serenaPath = path.join(repoRoot, SERENA_CONTEXT_REL);
  fs.mkdirSync(path.dirname(serenaPath), { recursive: true });
  fs.writeFileSync(serenaPath, serenaContent, 'utf-8');
}

function main() {
  /** @type {string[]} */
  const errors = [];
  const ledgerPath = path.join(repoRoot, LEDGER_REL);
  const planPath = path.join(repoRoot, PLAN_REL);
  const serenaPath = path.join(repoRoot, SERENA_CONTEXT_REL);
  const pkgPath = path.join(repoRoot, 'package.json');

  if (!fs.existsSync(ledgerPath)) {
    errors.push(`Missing ${LEDGER_REL}`);
  }
  if (!fs.existsSync(planPath)) {
    errors.push(`Missing ${PLAN_REL}`);
  }
  if (!fs.existsSync(pkgPath)) {
    errors.push('Missing root package.json');
  }
  if (errors.length > 0) {
    reportAndExit(errors, null);
  }

  /** @type {Record<string, any>} */
  let ledger;
  try {
    ledger = JSON.parse(fs.readFileSync(ledgerPath, 'utf-8'));
  } catch (err) {
    errors.push(`Invalid JSON in ${LEDGER_REL}: ${err instanceof Error ? err.message : String(err)}`);
    reportAndExit(errors, null);
  }

  if (syncMode) {
    try {
      syncSsot(ledger);
    } catch (err) {
      errors.push(err instanceof Error ? err.message : String(err));
      reportAndExit(errors, ledger);
    }
  }

  // 1. Validate PROGRESS_LEDGER.json schema
  if (ledger.schema_version !== '1.0.0') {
    errors.push(`PROGRESS_LEDGER.json: expected schema_version "1.0.0", got "${ledger.schema_version}"`);
  }
  for (const key of ['updated_at_utc', 'git_branch', 'git_head_sha', 'active_milestone']) {
    if (typeof ledger[key] !== 'string' || !ledger[key].trim()) {
      errors.push(`PROGRESS_LEDGER.json: missing or empty "${key}"`);
    }
  }
  if (!ledger.invariants || typeof ledger.invariants !== 'object') {
    errors.push('PROGRESS_LEDGER.json: missing invariants object');
  } else {
    if (ledger.invariants.child_html_max_bytes !== 20971520) {
      errors.push(`PROGRESS_LEDGER.json: invariants.child_html_max_bytes must be 20971520`);
    }
    if (ledger.invariants.zero_external_urls !== true) {
      errors.push(`PROGRESS_LEDGER.json: invariants.zero_external_urls must be true`);
    }
    if (ledger.invariants.allow_paid_gemini_fallback !== false) {
      errors.push(`PROGRESS_LEDGER.json: invariants.allow_paid_gemini_fallback must be false`);
    }
  }
  if (!ledger.completed_phases_summary || typeof ledger.completed_phases_summary !== 'object') {
    errors.push('PROGRESS_LEDGER.json: missing completed_phases_summary');
  } else {
    for (const dirKey of ['manifests_dir', 'archived_state_dir']) {
      const rel = ledger.completed_phases_summary[dirKey];
      if (!rel || !fs.existsSync(path.join(repoRoot, rel))) {
        errors.push(`PROGRESS_LEDGER.json: completed_phases_summary.${dirKey} missing on disk (${rel})`);
      }
    }
  }

  const rootPkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8'));
  const rootScripts = rootPkg.scripts || {};

  const milestones = Array.isArray(ledger.milestones) ? ledger.milestones : [];
  if (milestones.length === 0) {
    errors.push('PROGRESS_LEDGER.json: milestones[] must be a non-empty array');
  }

  /** @type {Map<string, any>} */
  const milestoneMap = new Map();
  let totalDeliverablesChecked = 0;
  let totalCommandsChecked = 0;

  for (const ms of milestones) {
    if (!ms || typeof ms.id !== 'string' || !ms.id.trim()) {
      errors.push('PROGRESS_LEDGER.json: milestone entry missing id');
      continue;
    }
    milestoneMap.set(ms.id, ms);
    if (!VALID_STATUSES.has(ms.status)) {
      errors.push(`Milestone ${ms.id}: invalid status "${ms.status}"`);
    }
    if (typeof ms.owner !== 'string' || !ms.owner.trim()) {
      errors.push(`Milestone ${ms.id}: missing owner`);
    }
    if (!Array.isArray(ms.deliverable_paths) || ms.deliverable_paths.length === 0) {
      errors.push(`Milestone ${ms.id}: deliverable_paths[] must be non-empty`);
    } else {
      for (const relPath of ms.deliverable_paths) {
        totalDeliverablesChecked += 1;
        const absPath = path.join(repoRoot, relPath);
        if (!fs.existsSync(absPath)) {
          errors.push(`Milestone ${ms.id}: missing deliverable_path on disk: ${relPath}`);
        }
      }
    }
    if (!Array.isArray(ms.verification_commands) || ms.verification_commands.length === 0) {
      errors.push(`Milestone ${ms.id}: verification_commands[] must be non-empty`);
    } else {
      for (const cmd of ms.verification_commands) {
        totalCommandsChecked += 1;
        errors.push(...validateVerificationCommand(cmd, rootScripts));
      }
    }
    if (ms.status === 'VERIFIED' && (typeof ms.last_verified_utc !== 'string' || !ms.last_verified_utc.trim())) {
      errors.push(`Milestone ${ms.id}: VERIFIED milestone must include last_verified_utc`);
    }
  }

  for (const reqId of REQUIRED_MILESTONES) {
    if (!milestoneMap.has(reqId)) {
      errors.push(`PROGRESS_LEDGER.json: missing required milestone "${reqId}"`);
    }
  }
  if (!milestoneMap.has(ledger.active_milestone)) {
    errors.push(`PROGRESS_LEDGER.json: active_milestone "${ledger.active_milestone}" not found in milestones[]`);
  }

  // 2. Validate ACTIVE_PLAN.md <-> PROGRESS_LEDGER.json parity
  const planContent = fs.readFileSync(planPath, 'utf-8');
  const parsedPlan = parseActivePlan(planContent);
  if (parsedPlan.activeMilestone !== ledger.active_milestone) {
    errors.push(
      `ACTIVE_PLAN.md parity mismatch: Active Milestone is "${parsedPlan.activeMilestone}", expected "${ledger.active_milestone}"`
    );
  }
  for (const [id, ms] of milestoneMap.entries()) {
    const planStatus = parsedPlan.statuses.get(id);
    if (!planStatus) {
      errors.push(`ACTIVE_PLAN.md parity mismatch: milestone "${id}" missing from milestone table`);
    } else if (planStatus !== ms.status) {
      errors.push(
        `ACTIVE_PLAN.md parity mismatch for ${id}: table status "${planStatus}" != ledger status "${ms.status}"`
      );
    }
  }

  // 3. Validate .serena/memories/active_chunk_context.md matches active_milestone
  if (!fs.existsSync(serenaPath)) {
    errors.push(`Missing ${SERENA_CONTEXT_REL}`);
  } else {
    const serenaMd = fs.readFileSync(serenaPath, 'utf-8');
    const serenaMsMatch = serenaMd.match(/Active Milestone\*\*:\s*`?([A-Za-z0-9_-]+)`?/i);
    const serenaMs = serenaMsMatch ? serenaMsMatch[1].trim() : null;
    if (serenaMs !== ledger.active_milestone) {
      errors.push(
        `${SERENA_CONTEXT_REL} mismatch: Active Milestone is "${serenaMs || 'missing'}", expected "${ledger.active_milestone}" (run with --sync)`
      );
    }
  }

  // 4. Validate git_head_sha is a valid commit in Git history (or matches HEAD)
  const headRes = runGit('git rev-parse HEAD');
  const branchRes = runGit('git rev-parse --abbrev-ref HEAD');
  if (headRes.ok) {
    let validCommit = false;
    try {
      execFileSync('git', ['cat-file', '-e', `${ledger.git_head_sha}^{commit}`], {
        cwd: repoRoot,
        stdio: ['ignore', 'pipe', 'pipe'],
      });
      validCommit = true;
    } catch {
      validCommit = false;
    }
    if (!validCommit && ledger.git_head_sha !== headRes.stdout) {
      errors.push(`PROGRESS_LEDGER.json: git_head_sha "${ledger.git_head_sha}" is not a valid commit in Git history`);
    }
  }
  if (branchRes.ok && branchRes.stdout !== 'HEAD' && branchRes.stdout !== ledger.git_branch) {
    errors.push(
      `PROGRESS_LEDGER.json: git_branch "${ledger.git_branch}" != current Git branch "${branchRes.stdout}"`
    );
  }

  reportAndExit(errors, {
    active_milestone: ledger.active_milestone,
    git_branch: ledger.git_branch,
    git_head_sha: ledger.git_head_sha,
    milestones_checked: milestones.length,
    deliverables_checked: totalDeliverablesChecked,
    commands_checked: totalCommandsChecked,
    synced: syncMode,
  });
}

/**
 * Print summary and exit with appropriate code.
 * @param {string[]} errors
 * @param {Record<string, any> | null} summary
 */
function reportAndExit(errors, summary) {
  if (jsonMode) {
    console.log(JSON.stringify({ passed: errors.length === 0, errors, summary }, null, 2));
    process.exit(errors.length === 0 ? 0 : 1);
  }
  if (errors.length > 0) {
    console.error(`❌ [reconcile_planning_ssot] FAILED (${errors.length} error(s)):`);
    for (const err of errors) {
      console.error(`  - ${err}`);
    }
    process.exit(1);
  }
  console.log(
    `✅ [reconcile_planning_ssot] PASSED: active_milestone=${summary.active_milestone}, milestones=${summary.milestones_checked}, deliverables=${summary.deliverables_checked}, commands=${summary.commands_checked}, branch=${summary.git_branch}, commit=${String(summary.git_head_sha).slice(0, 8)}${summary.synced ? ' (synced)' : ''}`
  );
  process.exit(0);
}

main();
