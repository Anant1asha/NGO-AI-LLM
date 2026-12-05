/**
 * @file scripts/lint_agents.mjs
 * @description Validates Hachi .og role blueprints and .claude/agents/*.md subagent personas.
 * Inspired by agency-agents/scripts/lint-agents.sh. Pure ESM JavaScript (zero TypeScript).
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const projectRoot = path.resolve(__dirname, '..');

const rolesDir = path.join(projectRoot, 'packages', 'hachi', 'src', 'hachi', 'default_skills', 'roles');
const claudeAgentsDir = path.join(projectRoot, 'packages', 'hachi', '.claude', 'agents');

/** @type {string[]} */
const errors = [];

/**
 * Validate a single .og role file.
 * @param {string} filePath
 */
function lintOgRole(filePath) {
  const rel = path.relative(projectRoot, filePath);
  const content = fs.readFileSync(filePath, 'utf-8');

  if (!content.includes('::meta')) {
    errors.push(`${rel}: missing ::meta block`);
  } else {
    for (const field of ['title:', 'version:', 'domain:', 'scope:', 'tools:']) {
      if (!content.includes(field)) {
        errors.push(`${rel}: ::meta missing required field "${field.slice(0, -1)}"`);
      }
    }
  }

  if (!content.includes('::index')) {
    errors.push(`${rel}: missing ::index block`);
  }
  if (!content.includes('::node[identity]')) {
    errors.push(`${rel}: missing ::node[identity]`);
  }
  if (!content.includes('::dense')) {
    errors.push(`${rel}: missing ::dense summary`);
  }
  if (!content.includes('::node[report-format]')) {
    errors.push(`${rel}: missing ::node[report-format]`);
  }
}

/**
 * Validate a single Claude Code .md subagent file.
 * @param {string} filePath
 */
function lintClaudeAgent(filePath) {
  const rel = path.relative(projectRoot, filePath);
  const content = fs.readFileSync(filePath, 'utf-8');
  const match = content.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  if (!match) {
    errors.push(`${rel}: missing valid YAML frontmatter (--- ... ---)`);
    return;
  }

  const frontmatter = match[1];
  const body = match[2].trim();

  if (!/^name:\s*\S+/m.test(frontmatter)) {
    errors.push(`${rel}: frontmatter missing required "name"`);
  }
  if (!/^description:\s*\S+/m.test(frontmatter)) {
    errors.push(`${rel}: frontmatter missing required "description"`);
  }
  if (body.length < 40) {
    errors.push(`${rel}: agent system prompt body is too short (<40 chars)`);
  }
}

let ogCount = 0;
if (fs.existsSync(rolesDir)) {
  const ogFiles = fs.readdirSync(rolesDir).filter((f) => f.endsWith('.og')).sort();
  for (const f of ogFiles) {
    lintOgRole(path.join(rolesDir, f));
    ogCount += 1;
  }
} else {
  errors.push(`Missing roles directory: ${rolesDir}`);
}

let mdCount = 0;
if (fs.existsSync(claudeAgentsDir)) {
  const mdFiles = fs
    .readdirSync(claudeAgentsDir)
    .filter((f) => f.endsWith('.md') && f.toLowerCase() !== 'readme.md')
    .sort();
  for (const f of mdFiles) {
    lintClaudeAgent(path.join(claudeAgentsDir, f));
    mdCount += 1;
  }
} else {
  errors.push(`Missing Claude agents directory: ${claudeAgentsDir}`);
}

if (errors.length > 0) {
  console.error(`Agent lint FAILED (${errors.length} error(s)) across ${ogCount} .og roles and ${mdCount} .md subagents:`);
  for (const err of errors) {
    console.error(`  - ${err}`);
  }
  process.exit(1);
}

console.log(`Agent lint PASSED: ${ogCount} .og roles and ${mdCount} .md subagents validated.`);
