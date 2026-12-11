/**
 * @file scripts/lint_agents.mjs
 * @description Validates Hachi .og role blueprints, .claude/agents/*.md subagent personas,
 * .agents/agents/*.md workspace operational subagents (ADR-002), .agents/skills/*\/SKILL.md,
 * and Aasha-AI/agents.json non-contamination. Pure ESM JavaScript (zero TypeScript).
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const projectRoot = path.resolve(__dirname, '..');

const rolesDir = path.join(projectRoot, 'packages', 'hachi', 'src', 'hachi', 'default_skills', 'roles');
const claudeAgentsDir = path.join(projectRoot, 'packages', 'hachi', '.claude', 'agents');
const workspaceAgentsDir = path.join(projectRoot, '.agents', 'agents');
const workspaceSkillsDir = path.join(projectRoot, '.agents', 'skills');
const pipelineAgentsJsonPath = path.join(projectRoot, 'Aasha-AI', 'agents.json');

const FORBIDDEN_PIPELINE_NAMES = new Set([
  'delivery-coordinator',
  'market-researcher',
  'growth-marketer',
  'full-stack-developer',
  'debug-test-engineer',
  'chief_of_staff',
  'marketer',
  'run_debug_test',
]);

const EXPECTED_PIPELINE_NAMES = [
  'IngestAgent',
  'AnalysisAgent',
  'DesignAgent',
  'AssessmentAgent',
  'LLEAgent',
  'QAAgent',
  'BrowserTesterAgent',
];

/** @type {string[]} */
const errors = [];

/**
 * Extract top-level YAML frontmatter key value (supports single-line and >- / | block scalars).
 * @param {string} frontmatter
 * @param {string} key
 * @returns {string}
 */
function getYamlField(frontmatter, key) {
  const lines = frontmatter.split(/\r?\n/);
  const keyRe = new RegExp(`^${key}:\\s*(.*)$`);
  for (let i = 0; i < lines.length; i += 1) {
    const m = lines[i].match(keyRe);
    if (!m) continue;
    const inline = m[1].trim();
    if (inline === '>-' || inline === '>' || inline === '|-' || inline === '|') {
      const block = [];
      for (let j = i + 1; j < lines.length; j += 1) {
        if (/^\s+\S/.test(lines[j])) {
          block.push(lines[j].trim());
        } else if (lines[j].trim() === '') {
          continue;
        } else {
          break;
        }
      }
      return block.join(' ').trim();
    }
    return inline.replace(/^["']|["']$/g, '').trim();
  }
  return '';
}

/**
 * Parse YAML frontmatter and body from a Markdown file.
 * @param {string} filePath
 * @returns {{ rel: string, frontmatter: string, body: string } | null}
 */
function readFrontmatterFile(filePath) {
  const rel = path.relative(projectRoot, filePath).replace(/\\/g, '/');
  const content = fs.readFileSync(filePath, 'utf-8');
  const match = content.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  if (!match) {
    errors.push(`${rel}: missing valid YAML frontmatter (--- ... ---)`);
    return null;
  }
  return { rel, frontmatter: match[1], body: match[2].trim() };
}

/**
 * Validate a single .og role file.
 * @param {string} filePath
 */
function lintOgRole(filePath) {
  const rel = path.relative(projectRoot, filePath).replace(/\\/g, '/');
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
  const parsed = readFrontmatterFile(filePath);
  if (!parsed) return;
  const { rel, frontmatter, body } = parsed;

  if (!getYamlField(frontmatter, 'name')) {
    errors.push(`${rel}: frontmatter missing required "name"`);
  }
  if (!getYamlField(frontmatter, 'description')) {
    errors.push(`${rel}: frontmatter missing required "description"`);
  }
  if (body.length < 40) {
    errors.push(`${rel}: agent system prompt body is too short (<40 chars)`);
  }
}

/**
 * Validate a workspace operational subagent (.agents/agents/*.md) per ADR-002.
 * @param {string} filePath
 */
function lintWorkspaceAgent(filePath) {
  const parsed = readFrontmatterFile(filePath);
  if (!parsed) return;
  const { rel, frontmatter, body } = parsed;

  if (!getYamlField(frontmatter, 'name')) {
    errors.push(`${rel}: frontmatter missing required "name"`);
  }
  if (!getYamlField(frontmatter, 'description')) {
    errors.push(`${rel}: frontmatter missing required "description"`);
  }
  if (getYamlField(frontmatter, 'subagent') !== 'true') {
    errors.push(`${rel}: frontmatter must enforce "subagent: true" (ADR-002)`);
  }
  if (getYamlField(frontmatter, 'mainAgent') !== 'false') {
    errors.push(`${rel}: frontmatter must enforce "mainAgent: false" (ADR-002)`);
  }
  if (getYamlField(frontmatter, 'inheritMcp') !== 'false') {
    errors.push(`${rel}: frontmatter must enforce "inheritMcp: false" (ADR-002 least-privilege)`);
  }
  const execPolicy = getYamlField(frontmatter, 'commandExecutionPolicy');
  if (execPolicy !== 'off' && execPolicy !== 'sandbox') {
    errors.push(`${rel}: frontmatter "commandExecutionPolicy" must be "off" or "sandbox" (got "${execPolicy}")`);
  }
  if (body.length < 40) {
    errors.push(`${rel}: workspace subagent body is too short (<40 chars)`);
  }
}

/**
 * Validate a single workspace skill directory (.agents/skills/<name>/SKILL.md).
 * @param {string} skillDir
 */
function lintWorkspaceSkill(skillDir) {
  const dirName = path.basename(skillDir);
  const skillFile = path.join(skillDir, 'SKILL.md');
  if (!fs.existsSync(skillFile)) {
    errors.push(`.agents/skills/${dirName}: missing SKILL.md (empty or malformed skill directory)`);
    return;
  }
  const parsed = readFrontmatterFile(skillFile);
  if (!parsed) return;
  const { rel, frontmatter, body } = parsed;

  if (!getYamlField(frontmatter, 'name')) {
    errors.push(`${rel}: frontmatter missing required "name"`);
  }
  if (!getYamlField(frontmatter, 'description')) {
    errors.push(`${rel}: frontmatter missing required "description"`);
  }
  if (body.length < 40) {
    errors.push(`${rel}: SKILL.md body is too short (<40 chars)`);
  }
}

/**
 * Validate Aasha-AI/agents.json contains only the 7 canonical pipeline agents
 * and zero leaked workspace operational subagent names.
 */
function lintPipelineAgentsJson() {
  if (!fs.existsSync(pipelineAgentsJsonPath)) {
    errors.push(`Missing canonical pipeline registry: ${pipelineAgentsJsonPath}`);
    return 0;
  }
  let parsed;
  try {
    parsed = JSON.parse(fs.readFileSync(pipelineAgentsJsonPath, 'utf-8'));
  } catch (err) {
    errors.push(`Aasha-AI/agents.json: invalid JSON (${err instanceof Error ? err.message : String(err)})`);
    return 0;
  }
  const list = Array.isArray(parsed.agents) ? parsed.agents : [];
  const names = new Set();
  for (const entry of list) {
    const name = String(entry?.name || '').trim();
    const id = String(entry?.id || '').trim();
    if (name) names.add(name);
    if (FORBIDDEN_PIPELINE_NAMES.has(name.toLowerCase()) || FORBIDDEN_PIPELINE_NAMES.has(id.toLowerCase())) {
      errors.push(`Aasha-AI/agents.json: forbidden workspace operational agent "${name || id}" leaked into canonical chapter pipeline`);
    }
  }
  for (const expected of EXPECTED_PIPELINE_NAMES) {
    if (!names.has(expected)) {
      errors.push(`Aasha-AI/agents.json: missing canonical pipeline agent "${expected}"`);
    }
  }
  return list.length;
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

let wsAgentCount = 0;
if (fs.existsSync(workspaceAgentsDir)) {
  const wsFiles = fs
    .readdirSync(workspaceAgentsDir)
    .filter((f) => f.endsWith('.md') && f.toLowerCase() !== 'readme.md')
    .sort();
  if (wsFiles.length === 0) {
    errors.push(`.agents/agents: no workspace subagent *.md files found`);
  }
  for (const f of wsFiles) {
    lintWorkspaceAgent(path.join(workspaceAgentsDir, f));
    wsAgentCount += 1;
  }
} else {
  errors.push(`Missing workspace agents directory: ${workspaceAgentsDir}`);
}

let wsSkillCount = 0;
if (fs.existsSync(workspaceSkillsDir)) {
  const skillDirs = fs
    .readdirSync(workspaceSkillsDir, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('.'))
    .map((d) => d.name)
    .sort();
  if (skillDirs.length === 0) {
    errors.push(`.agents/skills: no skill directories found`);
  }
  for (const dir of skillDirs) {
    lintWorkspaceSkill(path.join(workspaceSkillsDir, dir));
    wsSkillCount += 1;
  }
} else {
  errors.push(`Missing workspace skills directory: ${workspaceSkillsDir}`);
}

const pipelineCount = lintPipelineAgentsJson();

if (errors.length > 0) {
  console.error(
    `Agent lint FAILED (${errors.length} error(s)) across ${ogCount} .og roles, ${mdCount} .claude/agents, ${wsAgentCount} .agents/agents, ${wsSkillCount} .agents/skills, and ${pipelineCount} pipeline agents:`
  );
  for (const err of errors) {
    console.error(`  - ${err}`);
  }
  process.exit(1);
}

console.log(
  `Agent lint PASSED: ${ogCount} .og roles, ${mdCount} .claude/agents, ${wsAgentCount} .agents/agents, ${wsSkillCount} .agents/skills, and ${pipelineCount} canonical pipeline agents validated.`
);
