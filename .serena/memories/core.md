# AASHA AIOS Core Architecture & Ecosystem Identity

- **Project Root**: AASHA AI Learning Ecosystem (`aasha-learning-ecosystem-root` / `NGO AI LLM`).
- **Core Identity & Purpose**: This project **DOES NOT BUILD, PRE-TRAIN, OR FINE-TUNE LARGE LANGUAGE MODELS**. It is an **Autonomous AI Agent Ecosystem (AASHA AIOS)** for K-12 interactive education, featuring:
  - **Multi-Agent Orchestration**: 4-tier hierarchy documented in `docs/ORCHESTRATION.md` — CEO/Executive (`src/aasha/orchestrator/sixteen_stage_executive_loop.py`), Laya System 1 pre-router (`src/aasha/laya_router/`, `Aasha-AI/packages/llm-router/laya_classifier.ts`), 5 least-privilege workspace operational subagents (`.agents/agents/*.md`), and 7 canonical chapter pipeline agents (`IngestAgent`, `AnalysisAgent`, `DesignAgent`, `AssessmentAgent`, `LLEAgent`, `QAAgent`, `BrowserTesterAgent` in `Aasha-AI/agents.json` + `packages/hachi/`).
  - **Multi-Tier Agent Memory**: Serena Local Semantic Memory (`.serena/memories/`), Mem0 dual-write episodic store (`.scratch/mem0_store.json`), SQLite Operational Knowledge Graph (`aasha_operational.db`), and AST Codebase Graph (`graphify-out/graph.json`).
  - **Deterministic Multi-Tools & Foundation Engines**: PyMuPDF extraction, LaTeX math insulator (`Aasha-AI/packages/aasha-rules/math_insulator.ts`), KaTeX typography inliners, procedural Web Audio synthesizer, Headless Chrome CDP browser automation (`Aasha-AI/benchmarks/automated_browser_verification.js` / `scripts/automated_browser_verification.js`), and 20+ prebuilt simulation foundations (F01–F20 in `Aasha-AI/experience_registry/registry.json`).
  - **Curated Resources & Reusable Contracts**: Section 24 YAML Reusable Content Contracts (`Aasha-AI/content/contracts/`), bilingual Hindi dictionary databases (`Aasha-AI/aasha_dictionary_db.json`), and NCERT syllabus catalogs (`Aasha-AI/ncert_books.json`).
  - **Persistent Planning SSOT**: `docs/planning/ACTIVE_PLAN.md` and `docs/planning/PROGRESS_LEDGER.json` (reconciled via `node scripts/reconcile_planning_ssot.mjs`; legacy root cursors archived under `docs/archive/state/`).
  - **Procedural Skills**: Capability runbooks in `.agents/skills/` (`aasha-agent-team`, `aasha-ecosystem`, `aasha-ecosystem-orchestrator`, `aasha-prompt-compiler`, `anti-bleed`, `chapter-compile`, `karaka-compiler`, `laya-cadence`, `sprint-verifier`, `universal-sim-engine`, `hachi-agent-governance`, `windows-workstation-bootstrap`).
- **LLM Consumption Model**: External models are consumed strictly as *swappable reasoning engines* via the 3-Tier Anti-Bleed LLM Router (`Aasha-AI/packages/llm-router/openrouter_client.ts`). Models are reasoning tools, NOT the system being built.
- **Default Local Memory**: Serena MCP is the designated default local memory engine (`.serena/memories/`), organizing persistent architectural rules, invariant conventions, and domain knowledge.

## Sub-domain Memories
- Architecture & Technical Stack: `mem:tech_stack`
- Local Memory Architecture: `mem:local_memory`
- Development Commands & Windows Environment: `mem:suggested_commands`
- Code Rules & Invariants: `mem:conventions`
- Task Completion & Certification Gates: `mem:task_completion`
- Memory Architecture & Discovery Model: `mem:memory_maintenance`
