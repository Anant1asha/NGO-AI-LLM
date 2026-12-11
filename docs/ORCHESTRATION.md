# AASHA AIOS Multi-Tier Orchestration Architecture

This document defines the canonical **4-tier orchestration hierarchy** from the CEO / Executive layer (`SUPER_ADMIN_AIOS`) through the **Laya System 1 pre-router**, the **workspace operational team**, and the **canonical 7-agent chapter compilation pipeline & Hachi `.og` skill tree**.

All layers operate under strict non-overlapping authority boundaries, zero-token-bleed routing (`ALLOW_PAID_GEMINI_FALLBACK=false`), and the persistent planning Single Source of Truth (`docs/planning/`).

---

## 1. End-to-End Hierarchy Overview

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ Tier 1: CEO / Executive & Swarm Layer (SUPER_ADMIN_AIOS)                     │
│ - src/aasha/orchestrator/sixteen_stage_executive_loop.py                     │
│ - src/aasha/orchestrator/hydrogen_argon_swarm_router.py                      │
│ - scripts/aasha_continuous_loop.mjs                                          │
└──────────────────────────────────────┬───────────────────────────────────────┘
                                       │ Pre-flight classification & gating
                                       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ Tier 2: Laya System 1 Pre-Router (Zero-Token Gate & Anti-Bleed Cascade)      │
│ - Python: src/aasha/laya_router/{laya_system1_prerouter,bloom_cascade_router}.py
│ - Daemon: Aasha-AI/scripts/laya_task_classifier.py                           │
│ - Node/TS: Aasha-AI/packages/llm-router/{laya_classifier,openrouter_client}.ts
│ - CLI: scripts/set_laya_default.mjs (npm run laya:default / laya:test)       │
└──────────────┬───────────────────────────────────────────────┬───────────────┘
               │ Workspace delivery / research / dev           │ Chapter PDF -> HTML5
               ▼                                               ▼
┌──────────────────────────────────────────┐  ┌────────────────────────────────┐
│ Tier 3: Workspace Operational Team       │  │ Tier 4: Canonical 7-Agent      │
│ (.agents/agents/*.md + aasha-agent-team) │  │ Chapter Pipeline + Hachi .og   │
│                                          │  │                                │
│ - delivery-coordinator (read-only, off)  │  │ - Aasha-AI/agents.json         │
│ - market-researcher    (read+web, off)   │  │   (AGT-001 .. AGT-007)         │
│ - growth-marketer      (read+web, off)   │  │ - Aasha-AI/agent_orchestrator.ts
│ - full-stack-developer (sandbox)         │  │ - packages/hachi/              │
│ - debug-test-engineer  (sandbox)         │  │   - roles/*.og (27 blueprints) │
│                                          │  │   - .claude/agents/*.md (16)   │
│ STANDBY by default; direct parent only;  │  │   - scripts/hachi_bridge.mjs   │
│ NEVER leaked into Aasha-AI/agents.json   │  └────────────────────────────────┘
└──────────────────────────────────────────┘
```

---

## 2. Tier 1 — CEO / Executive Layer (`SUPER_ADMIN_AIOS`)

The top executive layer owns strategic prioritization, 16-stage lifecycle gating, independent QA separation, and bounded escalation:

- **16-Stage Executive Loop**: `src/aasha/orchestrator/sixteen_stage_executive_loop.py`
  - Defines `EXECUTIVE_ORCHESTRATION_ROSTER` (`SUPER_ADMIN_AIOS` as CEO plus 8 Chief Officers: `CHIEF_ENGINEER`, `CHIEF_DEVELOPER`, `CHIEF_SECURITY_PRIVACY`, `CHIEF_AI_ML`, `CHIEF_RESEARCHER`, `CHIEF_ANALYSIS`, `CHIEF_TESTER_DEBUGGER`, `CHIEF_MARKET_PLANNER`) and `CANONICAL_16_STAGES` (`STAGE_01_OBSERVE` through `STAGE_16_REPEAT_AND_CONTINUOUS_IMPROVEMENT`).
  - Enforces three structural safeguards:
    1. `evaluate_stage_applicability`: Marks irrelevant stages `NOT_APPLICABLE` with explicit rationale instead of forcing empty ceremonies.
    2. `enforce_independent_qa_certification`: Requires `builder_agent_id != verifier_agent_id` (`CHIEF_TESTER_DEBUGGER` is independent from `CHIEF_DEVELOPER`).
    3. `evaluate_true_task_completion`: Blocks `COMPLETE` if coding, integration, or defect repair remains incomplete.
- **Hydrogen ↔ Argon Swarm Router**: `src/aasha/orchestrator/hydrogen_argon_swarm_router.py`
  - `HydrogenArgonSwarmRouter` alternates between `HYDROGEN_ORCHESTRATE` (planning, `WorkerTaskContract` packaging with disjoint `allowed_paths`, independent QA) and `ARGON_EXECUTE` (bounded specialist execution across `RECON`, `CURRICULUM_TLN`, `LLE_DICTIONARY`, `SIM_VISUAL`, `ASSESSMENT_TEAS`, `OFFLINE_HTML5`, `BACKEND_SQLITE`, `INDEPENDENT_QA`).
  - Enforces `MAX_REPAIRS_PER_DEFECT = 2`; exhausting two repair attempts transitions to `BLOCKED_HIL`.
- **Continuous Loop Runner**: `scripts/aasha_continuous_loop.mjs` (`npm run laya:loop`, `npm run laya:loop:16`, `npm run laya:loop:audit`).

---

## 3. Tier 2 — Laya System 1 Pre-Router (Zero-Token Routing Gate)

Every unclassified prompt or pipeline task passes through Laya System 1 before touching any external LLM API:

- **Python Pre-Router & Bloom Cascade**:
  - `src/aasha/laya_router/laya_system1_prerouter.py`: `LayaSystem1PreRouter` + `detect_indic_language()` (sub-millisecond Unicode script detection across 9 Indic scripts) and daily spend-cap clamping.
  - `src/aasha/laya_router/bloom_cascade_router.py`: `SemanticBloomFilterRouter` (`m = 16384` bits, `k = 5` SHA-256 probes, `< 0.05 ms` classification) and `AdaptiveQuantizedModelCascade`.
- **Node/TS & Resident Daemon**:
  - `Aasha-AI/packages/llm-router/laya_classifier.ts`: Supervises the stdio daemon `Aasha-AI/scripts/laya_task_classifier.py` with an in-memory regex/trie fallback (`< 1 ms`) when Python is cold or unavailable.
  - `Aasha-AI/packages/llm-router/openrouter_client.ts`: Enforces the 3-tier anti-bleed cascade:
    - **Tier 1**: OpenRouter free pool (default for routine reasoning, queries, small edits).
    - **Tier 2**: Coding pool / Claude Code (multi-file synthesis, TypeScript/Node/Python engineering).
    - **Tier 3**: Gemini paid API reserve (`ALLOW_PAID_GEMINI_FALLBACK=false`; permitted strictly for explicit PDF vision ingestion, `> 100K` synthesis, authorized dual-benchmark QA, or `/boost`, with live USD ledger tracking in `router_usage.json`).
- **Default Policy Enforcement**: `scripts/set_laya_default.mjs` (`npm run laya:default`) and `npm run laya:test`.

---

## 4. Tier 3 — Workspace Operational Team (`.agents/agents/*.md`)

Workspace-level specialist subagents support delivery logistics, external EdTech intelligence, and scoped codebase engineering without altering sovereign governance or the canonical chapter pipeline. Governed by `.agents/skills/aasha-agent-team/SKILL.md` and ADR-002 (`.agents/rules/super_admin_governance.md` §10):

| Subagent File | Role | `commandExecutionPolicy` | `inheritMcp` | Core Boundary |
| :--- | :--- | :--- | :--- | :--- |
| `.agents/agents/delivery-coordinator.md` | Chief-of-Staff delivery logistics | `off` | `false` | Read-only coordination, milestone maps, dependency sequencing; never spawns subagents or approves PRs |
| `.agents/agents/market-researcher.md` | External K-12 & EdTech intel | `off` | `false` | Sourced external research (`search_web`, `read_url_content`); never edits files |
| `.agents/agents/growth-marketer.md` | Positioning & NGO outreach concepts | `off` | `false` | Drafts messaging and teacher guides; never publishes or mutates code |
| `.agents/agents/full-stack-developer.md` | Scoped engineering & `<aasha-sim>` | `sandbox` | `false` | Bounded edits in authorized paths; never edits sovereign rules or `agents.json` |
| `.agents/agents/debug-test-engineer.md` | Failure triage & targeted fixes | `sandbox` | `false` | Reproduces failures and runs targeted checks (max 2 repair attempts); never impersonates `QAAgent` |

### Mandatory ADR-002 Invariants
1. **Standby Default**: All 5 subagent definitions enforce `subagent: true` and `mainAgent: false`. They remain in **STANDBY** on disk until explicitly dispatched by the parent orchestrator with a bounded brief.
2. **Direct Orchestration Only**: Nested subagent-to-subagent spawning is prohibited. `delivery-coordinator` prepares handoff plans for the parent agent; it never invokes sibling agents directly.
3. **Least-Privilege MCP**: Every workspace subagent enforces `inheritMcp: false`.
4. **Zero Pipeline Contamination**: Workspace operational subagent names must **never** appear in `Aasha-AI/agents.json` or `Aasha-AI/agent_orchestrator.ts` (enforced mechanically by `npm run lint:agents`).

---

## 5. Tier 4 — Canonical 7-Agent Chapter Pipeline & Hachi `.og` Skill Tree

### 5.1 Canonical 7-Agent Chapter Pipeline (`Aasha-AI/`)
- **Registry**: `Aasha-AI/agents.json` defines the 7 pedagogical pipeline agents:
  1. `AGT-001 IngestAgent` (deterministic PyMuPDF + multimodal OCR fallback)
  2. `AGT-002 AnalysisAgent` (3–5 Concept Nodes, Pāṇinian Kāraka / Bloom verbs)
  3. `AGT-003 DesignAgent` (`parallelizable: true`, F01–F20 foundations, `<aasha-sim>`)
  4. `AGT-004 AssessmentAgent` (`parallelizable: true`, 3-tier gamified items, H1–H4 hints, zero-spoiler `m`)
  5. `AGT-005 LLEAgent` (`parallelizable: true`, Hindi glossing + `math_insulator.ts`)
  6. `AGT-006 QAAgent` (deterministic 200+ L-Truth benchmark, `<= 20,971,520` B bundle ceiling, zero-CDN audit)
  7. `AGT-007 BrowserTesterAgent` (headless Chrome CDP ergonomics, `>= 44x44px` touch targets, `scrollH <= winH + 5`)
- **Runtime Orchestrator**: `Aasha-AI/agent_orchestrator.ts`
  - Executes `AnalysisAgent` first, deeply freezes the upstream snapshot (`deepFreeze()`), runs `DesignAgent`, `AssessmentAgent`, and `LLEAgent` in a **bounded 2-worker Fork-Join pool (`RG-001`)** assembled in deterministic `JOIN_ORDER`, and enforces a **bounded 2-tier repair loop (`OI-003`)** with `QuarantinePacket` emission on exhaustion.

### 5.2 Hachi ObjectGraph (`.og`) Skill Tree & Claude Personas (`packages/hachi/`)
- **ObjectGraph Role Blueprints**: `packages/hachi/src/hachi/default_skills/roles/*.og` (27 roles covering core specialists, engineering reviewers, and the 7-stage pipeline `01_ingestion_extractor.og` .. `07_argon_loop_controller.og`).
- **Claude Code Subagent Personas**: `packages/hachi/.claude/agents/*.md` (16 personas mirroring Hachi guardrails).
- **3-Pass Retrieval & Node Bridge**: `scripts/hachi_bridge.mjs` (`npm run hachi -- search|peek|load|roles|doctor`) and `.agents/skills/hachi-agent-governance/SKILL.md`.
- **Workspace Skills**: `.agents/skills/*/SKILL.md` provides curated operational runbooks (`chapter-compile`, `karaka-compiler`, `aasha-prompt-compiler`, `aasha-ecosystem-orchestrator`, `aasha-agent-team`, `anti-bleed`, `sprint-verifier`, `laya-cadence`, etc.).

---

## 6. Persistent Planning SSOT & Anti-Hallucination Workflow

To eliminate fragmented state across sessions, **all** orchestration layers read and reconcile against one Persistent Planning SSOT:

1. **Before Planning or Dispatching Work**:
   - Read `docs/planning/ACTIVE_PLAN.md` (human-readable active plan, milestone table, blockers).
   - Read `docs/planning/PROGRESS_LEDGER.json` (machine-readable ledger with `active_milestone`, `milestones[]`, `deliverable_paths[]`, and `verification_commands[]`).
   - Legacy root cursors (`PC_ANTIGRAVITY_STATE.json`, `COLAB_ANTIGRAVITY_STATE.json`, `IDE_CLOUD_ASYNC_BUS.json`) are retired read-only snapshots under `docs/archive/state/`.
2. **After Completing Any Milestone**:
   - Run `node scripts/reconcile_planning_ssot.mjs` (verifies every path in `deliverable_paths[]` and every script in `verification_commands[]` exists on disk, checks ledger/plan parity, and syncs `.serena/memories/active_chunk_context.md`).
3. **4-Tier Local Memory Priming**:
   - Serena Local Memories (`.serena/memories/*.md`), Mem0 local episodic store (`.scratch/mem0_store.json`), SQLite operational graph (`aasha_operational.db`), and Graphify AST (`graphify-out/graph.json`) are synchronized and verified via `npm run memory:sync` and `npm run memory:prime`.

---

## 7. Verification Commands

| Gate | Command | What It Verifies |
| :--- | :--- | :--- |
| **Agent & Skill Governance** | `npm run lint:agents` | `packages/hachi` `.og` roles, `.claude/agents/*.md`, `.agents/agents/*.md` (ADR-002), `.agents/skills/*/SKILL.md`, and zero leak into `Aasha-AI/agents.json` |
| **Cross-IDE Rule Parity** | `npm run lint:superbrain` | 1:1 parity between `.agents/rules/*.md` and `.superbrain/rules/*.md`, scalar `globs: "**/*"` (zero `!!seq`), `SUPERBRAIN.md` invariants, zero secrets |
| **Laya Pre-Router** | `npm run laya:test` | Laya System 1 classifier, Indic isolation, and zero-bleed tier routing |
| **Memory Sync & Prime** | `npm run memory:sync` & `npm run memory:prime` | 7/7 rich Serena memories preserved (`>200` B guard in `scripts/jagiye_maakiran.ts`), Mem0, SQLite, Graphify AST |
| **Planning SSOT** | `node scripts/reconcile_planning_ssot.mjs` | `docs/planning/ACTIVE_PLAN.md` <-> `docs/planning/PROGRESS_LEDGER.json` parity & path verification |
| **Full Ecosystem Verify** | `npm run verify` | End-to-end server, PWA, K-12 audit, and Teacher CoPilot QA gates |
