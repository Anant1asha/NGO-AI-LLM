# Suggested Commands

## Chapter & Contract CLI
- Initialize Chapter Contract: `npm run chapter:init -- <Subject> <Class> <Topic>`
- Laya System 1 Pre-Router Test: `npm run laya:test`
- Rule Parity & Schema Audit: `npm run lint:superbrain` (validates 1:1 cross-IDE parity and verifies 0 `!!seq` arrays in `.agents/rules/*.md`)
- Agent & Skill Linter: `npm run lint:agents` (validates `.og` roles, `.claude/agents/*.md`, `.agents/agents/*.md`, `.agents/skills/*/SKILL.md`, and `Aasha-AI/agents.json` isolation)
- Secret Scan & CI Workflow Audit: `npm run lint:secrets` and `npm run lint:workflows`
- Graphify Update (AST): `npm run graphify:build` (or `graphify build`)
- Graphify Query: `graphify query "<question>"`

## Memory & Planning SSOT
- Sync 4-Tier Memory Engine: `npm run memory:sync`
- Prime & Verify Serena Core Memories: `npm run memory:prime`
- Reconcile Planning SSOT: `node scripts/reconcile_planning_ssot.mjs` (verifies `docs/planning/ACTIVE_PLAN.md` & `docs/planning/PROGRESS_LEDGER.json`)

## Benchmarks, Verification & Certification
- Ecosystem Verification Suite: `npm run verify` (`scripts/verify_ecosystem.mjs`)
- Sprint 5-Pillar Audit: `npm run verify:sprint` (or `npm run verify:sprint:quick`)
- QA L-Truth Benchmark: `npm run test:ltruth` (`node Aasha-AI/benchmarks/qa_ltruth_benchmark.js`)
- Master E2E Suite: `npm run test:master`
- Hachi Governance CLI: `npm run hachi -- doctor` / `npm run hachi -- roles`

## Continuous Loop & Safe Git
- Continuous Engineering Loop: `npm run laya:loop` (or `node scripts/aasha_continuous_loop.mjs --once`)
- Safe Commit / Push (Windows pathspec-safe): `npm run safe:commit` / `npm run safe:push`

## Windows / PowerShell Notes
- Use verbatim here-strings (`@' ... '@ | Set-Content -Encoding UTF8`) for PowerShell file creation with backticks or LaTeX.
- Avoid raw destructive shell commands (`Remove-Item`, `rm -rf`) without verification.
- Never enumerate >50 files on Windows CLI `git add`; use `git add -u` or `npm run safe:commit`.
