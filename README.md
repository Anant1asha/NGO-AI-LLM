# AASHA Learning Ecosystem & AIOS

Offline-first K-12 and vocational learning platform built for rural and low-connectivity learning centres across India, powered by the **AASHA AIOS** multi-tier orchestration and verification runtime.

- **28 NCERT/FLN Chapters** across Grades 1–12 (`HITL_REVIEW_QUEUE/K12_CURRICULUM_INDEX.json`)
- **Offline-First Student & Facilitator PWA** (`Aasha-AI/aasha-student-pwa/sw.js` + Merkle-verified `src/sw_cache_manifest.json` across `56` precached static/bundle files; `<= 20 MiB` per child module, `0` external URLs)
- **Universal Book-to-HTML5 Compiler** (`src/aasha/orchestrator/book_to_html_compiler.py`) turning PDF/TXT textbooks into interactive offline chapters with OCR & embedded figures
- **Teacher & Facilitator CoPilot** (`Aasha-AI/aasha-pipeline-with-master-json/output/g4_teacher_copilot/Teacher_Facilitator_CoPilot_v5.html`) with cohort analytics, Seva certificates, and bilingual Parent SMS
- **4-Tier Orchestration & Persistent Planning SSOT** (`docs/ORCHESTRATION.md`, `docs/planning/ACTIVE_PLAN.md`, `docs/planning/PROGRESS_LEDGER.json`)

---

## Architecture at a Glance

```text
+-----------------------------------+      LAN / Offline Sync      +------------------------------------+
| Student & Facilitator PWA         | <--------------------------> | Centre Fastify + SQLite Server     |
| Aasha-AI/aasha-student-pwa/       |  HITL reviews, TEAS events,  | Aasha-AI/server/server.js          |
| (sw.js, src/app.js, features/)    |  Seva certs, LAN share packs | (better-sqlite3, buildServer())    |
+-----------------------------------+                              +------------------------------------+
                 ^                                                                  ^
                 | 0-URL <=20MiB HTML5 bundles                                      |
                 |                                                                  |
+-----------------------------------+                              +------------------------------------+
| Book-to-HTML5 Compiler            |                              | Teacher CoPilot (Offline HTML5)    |
| src/aasha/orchestrator/           |                              | Teacher_Facilitator_CoPilot_v5.html|
|   book_to_html_compiler.py        |                              | (0 external URLs, 32-pt QA gate)   |
+-----------------------------------+                              +------------------------------------+
```

See [ARCHITECTURE.md](./ARCHITECTURE.md) for REST endpoints, database lifecycle, offline sync contracts, and [docs/ORCHESTRATION.md](./docs/ORCHESTRATION.md) for the 4-tier agent hierarchy (`SUPER_ADMIN_AIOS` -> Laya System 1 -> `.agents/agents/` -> `Aasha-AI/agents.json`).

---

## 60-Second Quickstart

### Prerequisites
- **Node.js** `>= 20` (tested on Node `v24+`)
- **Python** `>= 3.11` (managed via `pyproject.toml` and `.venv/`)
- Optional for scanned PDF OCR: `pdftoppm` (`poppler-utils`) and `tesseract`

### 1. Install Node Dependencies & Python Environment
```bash
npm install
npm --prefix Aasha-AI install
npm --prefix Aasha-AI/server install
npm --prefix Aasha-AI/server rebuild better-sqlite3
uv sync --all-groups
```
*(Note: On Windows, `scripts/lib/python_bin.mjs` automatically resolves `PYTHON_BIN`, repo `.venv\Scripts\python.exe`, or `python`.)*

### 2. Run the Unified Verification Suite
```bash
npm run verify
```
Runs all **9** core ecosystem checks (`scripts/verify_ecosystem.mjs`):
1. Studio Book Compile HTTP (`tests/test_studio_book_compile_http.mjs`)
2. K-12 Curriculum & Seva HTTP (`tests/test_k12_curriculum_http.mjs`)
3. HITL Review HTTP (`tests/test_hitl_review_http.mjs`)
4. HITL Sync Replay HTTP (`tests/test_hitl_sync_replay_http.mjs`)
5. PWA Service Worker Precache & Merkle (`tests/test_phase_fg_offline_pwa_sw_precache.mjs`)
6. K-12 Ecosystem Audit (`scripts/audit_k12_ecosystem.mjs`)
7. Teacher CoPilot Python Unit Tests (`tests/test_phase_g4_knowledge_graph_and_teacher_copilot.py`)
8. Teacher CoPilot HTML5 QA (`Aasha-AI/aasha-pipeline-with-master-json/qa/run_qa.js`)
9. Persistent Planning SSOT Reconciliation (`scripts/reconcile_planning_ssot.mjs`)

### 3. Additional Verification & Runtime Commands
```bash
npm run verify:sprint          # 5-pillar security, parity, CI workflow, SSOT, RG-001, OI-003, OI-001 (writes .scratch/SPRINT_VERIFICATION_REPORT.md by default)
npm run test:all               # Aasha-AI + aasha-studio + multi-agent-tui suites
npm run hachi:test             # Isolated Hachi package pytest suite (packages/hachi/.venv)
npm run lint:superbrain        # 1:1 rule parity (.agents/rules <-> .superbrain/rules)
npm run lint:agents            # Hachi .og roles, .claude/agents, .agents/agents, .agents/skills, agents.json
npm run laya:test              # Laya System 1 pre-router zero-token test
npm run planning:reconcile     # Verify docs/planning/ACTIVE_PLAN.md <-> PROGRESS_LEDGER.json
npm run workspace:sync:verify  # Verify 0 drift between Downloads and My Drive workspaces
```

### 4. Start the Local Centre Server
```bash
npm --prefix Aasha-AI/server start
```
Starts `Aasha-AI/server/server.js` on `http://0.0.0.0:3000` (override with `PORT` / `HOST` / `AASHA_DB_PATH`).

---

## Repository Structure

| Path | Purpose |
| :--- | :--- |
| `Aasha-AI/aasha-student-pwa/` | Offline-first Student & Facilitator PWA (`sw.js`, `src/app.js`, `src/features/`, `src/sw_cache_manifest.json`) |
| `Aasha-AI/server/` | Local Centre Fastify + `better-sqlite3` API server (`server.js`, `tests/*.test.js`) |
| `Aasha-AI/aasha-pipeline-with-master-json/` | Chapter assembly pipeline (`src/aasha/cli.py`), `qa/run_qa.js`, templates, and generated HTML5 packs |
| `Aasha-AI/packages/` | TypeScript runtime libraries (`llm-router/`, `memory-engine/`, `canonical-ir/`, `v6-engine/`, `aasha-rules/`) |
| `Aasha-AI/agents.json` | Canonical 7-agent pedagogical chapter pipeline (`AGT-001`..`AGT-007`) |
| `aasha-studio/` | Aasha Studio monorepo (`packages/core/`, `apps/cli/`) |
| `multi-agent-tui/` | Terminal Multi-Agent HIL Console (`src/`, `dist/`, `package.json`) |
| `packages/hachi/` | Hachi ObjectGraph (`.og`) skill engine (`roles/*.og`, `.claude/agents/*.md`) |
| `src/aasha/` | Unified Python package (`orchestrator/`, `laya_router/`, `f27_sim/`, `offline_synthesizer/`, `benchmark/`) |
| `scripts/` | Verification gates, linters, Laya loops, SSOT reconciler (`reconcile_planning_ssot.mjs`), and dual-workspace sync (`sync_workspaces.mjs`) |
| `tests/` | Root Python unit suites and Node ESM HTTP/SW integration suites (with offline shims in `tests/offline_shims/`) |
| `docs/planning/` | Persistent Planning SSOT (`ACTIVE_PLAN.md`, `PROGRESS_LEDGER.json`) |
| `docs/ORCHESTRATION.md` | Canonical 4-tier orchestration architecture (`SUPER_ADMIN_AIOS` -> Laya -> `.agents/agents/` -> 7-agent pipeline) |
| `docs/audits/` & `docs/archive/` | Subsystem engineering audits, historical verification reports (`docs/archive/VERIFICATION_REPORT_G30.md`), and retired state snapshots (`docs/archive/state/`) |
| `manifests/` | Certified Phase E/G/W6 JSON manifests |
| `.agents/` & `.superbrain/` | Workspace subagents (`.agents/agents/`), skills (`.agents/skills/`), and 1:1 mirrored governance rules |
| `.serena/memories/` | Persistent local semantic memories (`core.md`, `conventions.md`, `active_chunk_context.md`, etc.) |
| `HITL_REVIEW_QUEUE/` | 28 NCERT/FLN Arena HTML5 bundles and `K12_CURRICULUM_INDEX.json` |
| `AASHA_Visual_Mass_Harvest_Phase3/` | 21 AVR-P301..P321 offline visual simulation mechanics |

### Top-Level Directories

- `agent/`: Legacy `html-anything` skill archive (superseded by `.agents/`).
- `apsl-backend-foundation/`: Backend foundation reference schemas and test fixtures.
- `assets/`: Local offline JS/CSS/font CDN bundle assets (`assets/cdn/`).
- `benchmarks/`: Deterministic L-Truth (`qa_ltruth_benchmark.js`) and headless browser QA harnesses.
- `HITL_REVIEW_QUEUE/`: 28 NCERT/FLN Arena HTML5 modules (`*_Arena.html`) and `K12_CURRICULUM_INDEX.json`.
- `AASHA_Visual_Mass_Harvest_Phase3/`: 21 harvested AVR-P301..P321 interactive physics/math simulation mechanics.
- `manifests/`: Certified Phase E/G/W6 release and telemetry manifests.
- `notebooks/`: Handover and Colab execution notebooks (`ngo_Ai_Argon_Handover_v7.ipynb`).
- `output/`: Generated chapter and audit outputs retained for verification.
- `raw_source_vault/`: Cleanroom source metadata and harvested open-source reference assets (`PhET`, etc.).
- `vendor_cache/`: Offline server/curriculum vendor cache fixtures (`defaults_expanded_v2.json`, `server.js`).
- `docs/archive/`: Retired root reports (`VERIFICATION_REPORT_G30.md`, `UNIFIED_MVP_PLAN.md`), loop snapshots, and `docs/archive/state/`.

---

## Engineering Standards

- **Zero External URLs**: Every generated offline child HTML5 file and Teacher CoPilot HTML file must make `0` external `http://` or `https://` requests.
- **20 MiB Bundle Cap**: Every child chapter HTML5 bundle must stay `<= 20,971,520` bytes (`20 MiB`).
- **Zero-Token-Bleed Routing**: `ALLOW_PAID_GEMINI_FALLBACK=false` is enforced across `Aasha-AI/packages/llm-router/` and `src/aasha/laya_router/`.
- **Security Gate**: Staged commits are scanned via `node scripts/lint_staged_secrets.mjs` (`npm run lint:secrets`).

See [CONTRIBUTING.md](./CONTRIBUTING.md) for branching, commit hygiene, verification gates, and dual-workspace sync rules.
