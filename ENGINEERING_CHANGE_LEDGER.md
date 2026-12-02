# AASHA AIOS + Aasha Studio — Persistent Change & Contribution Ledger

**Project:** Annanth Aasha Foundation — AI-Powered Gamified Learning & AIOS  
**Target MVP Deadline:** December 31, 2026  
**Governing Protocol:** Recurring Source-Aware Engineering & Product Execution (`OBSERVE → RECONCILE → AUDIT → PRIORITIZE → PLAN → REUSE → IMPLEMENT → TEST → DEBUG → VERIFY → RECORD → REPEAT`)

---

## Ledger Entry: RUN-20261116-01 (Second Workstation D Onboarding & Ecosystem Restoration)

| Field | Recorded Value |
| :--- | :--- |
| **Run ID** | `RUN-20261116-01` |
| **Timestamp** | `2026-11-16T17:15:00+05:30` |
| **Operating Mode** | **Mode D (Local Workstation D - `C:\Users\Ritik\My Drive\NGO AI LLM`)** |
| **Repository A (`NGO-AI-LLM`)** | Branch: `master` \| Origin: `https://github.com/Anant1asha/NGO-AI-LLM.git` (PAT Scrubbed) |
| **Repository B (`Aasha-AI`)** | Branch: `aios/v2-bootstrap` \| Origin: `https://github.com/Anant1asha/Aasha-AI.git` (PAT Scrubbed) |
| **Repository C (`aasha-studio`)** | Branch: `main` \| Workspaces: `packages/core`, `apps/cli` (Dependencies Installed & Built) |

### Change Records (`RUN-20261116-01`)
* **`CHG-20261116-001` (Core Tooling)**: Installed `pnpm` (12.21.0), `graphify-cli` (0.1.0 via `uv tool`), and `serena-agent` (2.1.0 via `uv tool`); added VS Code CLI `bin` and `.local\bin` to user PATH.
* **`CHG-20261116-002` (Serena MCP & Startup Self-Healing)**: Initialized Serena global config, registered project `NGO AI LLM`, registered `serena` MCP into Antigravity `mcp_config.json`, removed broken `gopls-mcp-server`, and fixed `scripts/jagiye_maakiran_startup.ps1` to resolve dynamic `$PSScriptRoot`. Verified priming via `npm run memory:prime` (7/7 memories online, 8035 AST nodes).
* **`CHG-20261116-003` (Repository Restoration & Build)**: Configured `tsconfig.json` for `aasha-studio/packages/core`, compiled `@aasha/engine` dist bundle, verified `aasha studio` CLI; added tsx CJS hook in `test_orchestration_ecosystem.js` (29/29 tests passed in 539ms).
* **`CHG-20261116-004` (Zero-Leakage Security Scrub)**: Sanitized git remote URLs across `NGO-AI-LLM` and `Aasha-AI` to remove embedded GitHub Personal Access Tokens.

---

## Ledger Entry: RUN-20261030-03

| Field | Recorded Value |
| :--- | :--- |
| **Run ID** | `RUN-20261030-03` |
| **Timestamp** | `2026-10-30T23:25:00+05:30` |
| **Operating Mode** | **Mode C + Sandbox Compute** (Google Drive synchronized workspace accessible; full TypeScript/CommonJS orchestration & gamified assessment ecosystem built, debugged, tested, and verified in cloud sandbox and synced to Google Drive) |
| **Repository A (`NGO-AI-LLM`)** | Branch: `master` \| Baseline Commit SHA: `43760f8a9937a282eaff169ea5bb1a9a80854d74` |
| **Repository B (`Aasha-AI`)** | Branch: `aios/v2-bootstrap` \| Baseline Commit SHA: `3a5d943a36a5b618cf051120cea8129787bdb746` |
| **Repository C (`aasha-studio`)** | Branch: `main` \| Baseline Commit SHA: `1500a724b5b976b0dc893d1a274631` |

### Change Records (`RUN-20261030-03` — Core AI Agent Orchestration & Gamified Assessment Engine Hardening)

#### 9. `CHG-20261030-009` — Harden `agent_orchestrator.ts` (Fix String-Completion Crash, DeepFreeze JSON Parsing, Deterministic Agent Wiring & Pipeline Telemetry)
* **Status:** `VERIFIED` & Synced to Google Drive (`Aasha-AI/agent_orchestrator.ts`)
* **Issues Addressed:**
  1. `getLLMCompletion()` returned `Promise<string>`, whereas `agent_orchestrator.ts` accessed `response.content || JSON.stringify(response)` (double-stringifying raw JSON strings) and mutated `(response as any).iec_experience = iecCompilation` (throwing `TypeError: Cannot create property 'iec_experience' on string` in strict mode).
  2. `analysisSnapshot = JSON.parse(JSON.stringify(analysisResult.content || analysisResult))` left `analysisSnapshot` as an unparsed raw string before `deepFreeze()`, corrupting downstream prompts for `DesignAgent`, `AssessmentAgent`, and `LLEAgent`.
  3. `IngestAgent`, `QAAgent`, and `BrowserTesterAgent` returned hardcoded `'DETERMINISTIC_OK'` no-op stubs instead of executing real deterministic ingestion segmentation, `AASHAGatekeeper` / `QuestionSchemaValidator` audits, and DOM/offline/touch-target (`>=44px`) verification.
* **Implementation:** Normalized all completer responses via `normalizeCompletionResponse()`, added `parseAgentContentSafe()` prior to recursive `deepFreeze()`, wired real deterministic execution into `IngestAgent`, `QAAgent`, and `BrowserTesterAgent`, and added per-stage latency/repair telemetry to `PipelineResult`.
* **Artifact Size & Hash:** `25,596 bytes` \| `sha256: 8f7e30ebddeb807a76bd95eef3ae0fc501a687695344d3eadc1e9130e5365cc8`
* **Verification Evidence:** `node test_orchestration_ecosystem.js` Suite 4 (`4.1`–`4.7` `PASS`: Fork-Join concurrency, 2-tier self-repair recovery, QuarantineError escalation, and downstream blocking verified).

#### 10. `CHG-20261030-010` — Harden `openrouter_client.ts` & `lle_cascade.ts` (0ms Completion & Dictionary Caching + Sentence Math Insulation)
* **Status:** `VERIFIED` & Synced to Google Drive (`Aasha-AI/packages/llm-router/`)
* **Issues Addressed:**
  1. `lle_cascade.ts` read and `JSON.parse()`-ed `hi.json` from disk on every single word lookup (`O(N)` synchronous disk reads per chapter) and only insulated single-token regexes rather than full sentences with embedded LaTeX.
  2. `openrouter_client.ts` lacked deterministic completion caching and crashed when `dotenv` was absent from `node_modules`.
* **Implementation:** Added in-memory `_dictCache` (`<1ms` lookups) and `translateTextWithMathInsulation()` using `MathInsulator.tokenize()` / `restore()` in `lle_cascade.ts`, plus SHA-256 completion caching (`_completionCache`), safe `.env` loading, and `normalizeCompletionResponse()` in `openrouter_client.ts`.
* **Artifact Sizes & Hashes:**
  * `openrouter_client.ts`: `18,346 bytes` \| `sha256: 00e3b4ba09683a84466e5b0feb6e435fda42da3cc4de95e583ad0201972b137d`
  * `lle_cascade.ts`: `13,349 bytes` \| `sha256: b2522e5ec022ca77015e6dfeb3ae8b84f731441f8e0afa2a3abda6a7e103efa4`
* **Verification Evidence:** `node test_orchestration_ecosystem.js` Suites 1 & 2 (`1.1`–`1.5`, `2.1`–`2.4` `PASS`: 3 dictionary lookups in `1ms`, math insulation verified on `x`, `42`, `\frac{a}{b}`, `2x + 4 = 10`, and `\( 2x + 5 = 15 \)`).

#### 11. `CHG-20261030-011` — Harden `context_bus.ts`, `memo0_dual_provider.ts`, & `sqlite_graph_provider.ts` (Eliminate Event-Loop Blocking Subprocess Spawns & Substring False Positives)
* **Status:** `VERIFIED` & Synced to Google Drive (`Aasha-AI/packages/memory-engine/`)
* **Issues Addressed:**
  1. `Memo0DualProvider` and `SQLiteGraphProvider` spawned synchronous Python subprocesses (`spawnSync`) on every `buildAgentContext()` call (16 blocking process spawns per chapter pipeline), serializing the `Promise.all` Fork-Join stage and failing on Linux where Python is `python3`.
  2. `Memo0DualProvider.searchMemory()` used raw substring `text.includes(w)`, causing short tokens like `"fun"` or `"in"` to false-match unrelated records containing `"function"` or `"linear"`.
* **Implementation:** Added dynamic `venv -> python3 -> python` resolution, native in-memory read-through caches for both `aasha_local_memory.json` and SQLite ontology edges, word-boundary token matching (`\bword\b`) in `Memo0DualProvider.searchMemory()`, and a 60s TTL context cache in `ContextBus` (`0ms` warm context assembly, `4ms` cold).
* **Artifact Sizes & Hashes:**
  * `context_bus.ts`: `4,750 bytes` \| `sha256: c1f7118d6ce6ea5f9b596470534a8ee55e1f1d161b847c4ae85fc6146985e4e8`
  * `memo0_dual_provider.ts`: `9,338 bytes` \| `sha256: 83370744e3c7ed8fdd0d73316aa94b60c47bef2e1e41006d9bb71fcda731fcd2`
  * `sqlite_graph_provider.ts`: `6,002 bytes` \| `sha256: 272abdab470c8e8aecb2d5b57b2c9ea03b936e14fa10cb2ddee678de8795904a`
* **Verification Evidence:** `node test_orchestration_ecosystem.js` Suite 3 & Test `4.6` (`3.1`–`3.5`, `4.6` `PASS`: `0ms` warm context build, zero poisoned records in memory after quarantine).

#### 12. `CHG-20261030-012` — Fix `canonical_ir_schema.ts` False-Positive Spoiler Regex & Align `v6_runtime_bus.ts` + `v6_compiler.ts` with Canonical TEAS v1.0.0
* **Status:** `VERIFIED` & Synced to Google Drive (`Aasha-AI/packages/canonical-ir/` & `Aasha-AI/packages/v6-engine/`)
* **Issues Addressed:**
  1. `canonical_ir_schema.ts` line 259 used `/\b(is|giving|becomes|instead of|to get|yielding|result is|should be)\b/i`, which matched the ordinary English word `"is"` in any distractor explanation and caused `V6Compiler.compile()` to reject valid Canonical IR v1.1.0 payloads.
  2. `v6_runtime_bus.ts` and `v6_compiler.ts` seeded `historicalScore: 0.5, recentScore: 0.5` and computed a recursive moving average with threshold `0.8` and no minimum-attempt gate or duplicate-attempt guard, drifting from canonical `teas_contract.json` (`AASHA-TEAS-CANONICAL` v1.0.0: `0.6 * all_accepted + 0.4 * last_5_accepted`, `minimum_attempts: 3`, `progression_threshold: 0.75`, `simulation_bonus: 0`).
* **Implementation:**
  1. Replaced the broken `\b(is|...)\b` regex in `canonical_ir_schema.ts` with accurate spoiler-phrase and target-answer leakage detection plus mandatory non-empty `distractor_explanation` checks on all wrong options.
  2. Updated `V6RuntimeBus` (`v6_runtime_bus.ts`) and inline `Bus` / `V6Exp` (`v6_compiler.ts`) to implement exact `AASHA-TEAS-CANONICAL` v1.0.0 60/40 sliding-window scoring, `minimumAttempts = 3`, `progressionThreshold = 0.75`, `simulationBonus = 0`, `BUG-002` idempotent `itemId` deduplication, and `"Skip this activity"` learner agency controls.
* **Artifact Sizes & Hashes:**
  * `canonical_ir_schema.ts`: `11,265 bytes` \| `sha256: d4691cc07819707121c0cbb74bab57b57ef25bf9fe3c2b2dbd2b23c6f1f1b240`
  * `v6_runtime_bus.ts`: `9,753 bytes` \| `sha256: da0081233ea79c81c12f9981ed9457adef1de7cc04ee34b2403d8abcd6dd5c62`
  * `v6_compiler.ts`: `34,310 bytes` \| `sha256: 56b62dadfd5dfebe60c51e3e3b1e71b05d68534b4b1fc451f70673bf7022779d`
* **Verification Evidence:** `node test_orchestration_ecosystem.js` Suite 5 (`5.1`–`5.9` `PASS`, including **`100/100 [PASSED]`** on `qa_ltruth_benchmark.js` for the compiled V6 HTML5 bundle).

#### 13. `CHG-20261030-013` — Provision End-to-End Orchestration & Gamified Assessment Verification Suite (`test_orchestration_ecosystem.js`)
* **Status:** `VERIFIED` & Synced to Google Drive (`Aasha-AI/benchmarks/test_orchestration_ecosystem.js`)
* **Implementation:** Built a 30-assertion deterministic verification harness testing all 5 subsystems (`openrouter_client`, `lle_cascade`, `context_bus`/`memo0`/`sqlite_graph`, `agent_orchestrator`, and `v6_runtime_bus`/`v6_compiler`/`canonical_ir_schema`).
* **Artifact Size & Hash:** `37,551 bytes` \| `sha256: 44b450abcd0dce50f793936aa6203bcf9d2396d5c57658907557ce831f5ce9f9`
* **Verification Evidence:** `30/30 TESTS PASSED in 403ms`.

---

## Ledger Entry: RUN-20261030-02

| Field | Recorded Value |
| :--- | :--- |
| **Run ID** | `RUN-20261030-02` |
| **Timestamp** | `2026-10-30T22:54:00+05:30` |
| **Operating Mode** | **Mode C + Sandbox Compute** (Google Drive synchronized workspace accessible; external Colab link `1XPLBrKkB_nzrEWNUq3Z2plxnnq1VUJk2` not shared with `annantaashafoundation.org@gmail.com` (`Not Found`); executed full Python/Node remediation in cloud sandbox and provisioned `AASHA_AIOS_Colab_Pipeline_Runner.ipynb` + `PC_ANTIGRAVITY_STATE.json` directly in Drive) |

### Change Records (`RUN-20261030-02`)
* **`CHG-20261030-004` (`ComparingQuantities_Percentage_Class8_Gamified_v5_(1)_Enhanced_v6.html`)**: Fixed 41 spoilers & 7 missing `intro` steps → `100/100 [PASSED]` (`1iPjhZtbusb8icit9vpeLwhc9YlmbRHAX`).
* **`CHG-20261030-005` (`Perimeter_Area_Gamified_v5_(2)_Enhanced_v6.html`)**: Fixed 37 spoilers → `100/100 [PASSED]` (`1UxQTY7gE2hzJMm0oYW4S4FhOiT5iAUrY`).
* **`CHG-20261030-006` (`Polynomials_Class10_Gamified_v5_(1)_Enhanced_v6.html`)**: Fixed 33 spoilers & 7 missing `intro` steps → `100/100 [PASSED]` (`1kTsAN22RPqmEtT00q6gCOd-ET-je3Ake`).
* **`CHG-20261030-007` (`Fractions_Gamified_v5_(2)_Enhanced_v6.html`)**: Replaced 6.58 MB Base64 GPL-v3 PhET blob (`BUG-001` & `DEC-001`) with 194.73 KB MIT-native SVG Fraction Lab and fixed 29 spoilers → `100/100 [PASSED]` (`1cA028j-PlukSVnYXdZvZbZrHGnW6Ck-y`).
* **`CHG-20261030-008` (`AASHA_AIOS_Colab_Pipeline_Runner.ipynb` & `PC_ANTIGRAVITY_STATE.json`)**: Provisioned Colab runner (`1XB-vl3u-SEwj2mBOBmmq9Cy5JDb2c9Ut`) and state manifest (`1d9k-lyK2KAF9g9-I0qeqqExEqQkUOd8-`).

---

## Ledger Entry: RUN-20261028-01 (Historical Baseline)

* **`CHG-20261028-001` (`Aasha-AI/benchmarks/qa_ltruth_benchmark.js`)**: Replaced regex boundary parser in `extractJsonVar()` with a deterministic balanced bracket/brace scanner (`1aizTOTR-M8y_igyI-0Bc_eW7friNOAz-`).
* **`CHG-20261028-002` (`Aasha-AI/chapters/SquareCubeRoots_Class8_Gamified_v5_Enhanced_v6.html`)**: Fixed 2 distractor spoilers (`wu_02_it07`, `dd_14_fio24`), achieving `100/100` (`1YX6IguBOE_AuCxSn0wbPqSarsFflS2d-`).
* **`CHG-20261028-003` (`test_kingsmath_chapter.html`)**: Added missing `distractor_explanation` on `ast:q1` Option 2, achieving `100/100` (`1vsH054uC2Sxnxhw3h4T06Nzl6iDqos5h`).