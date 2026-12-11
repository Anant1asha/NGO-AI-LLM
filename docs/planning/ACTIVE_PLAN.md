# AASHA AIOS Active Plan (Persistent Planning SSOT)

- **Active Milestone**: `M4`
- **Git Branch**: `aios/v2-bootstrap`
- **Primary Workspace**: `c:\Users\Ritik\Downloads\NGO AI LLM`
- **Synced Mirror Workspace**: `c:\Users\Ritik\My Drive\NGO AI LLM`
- **Machine Ledger**: `docs/planning/PROGRESS_LEDGER.json`
- **Reconciliation Gate**: `npm run planning:reconcile` (`node scripts/reconcile_planning_ssot.mjs`)

---

## Milestone Status Table

| ID | Milestone | Status | Owner | Summary |
| :--- | :--- | :--- | :--- | :--- |
| **M1** | Repo Clutter Cleanup, Dir Restructuring & Dual-Root Archive | VERIFIED | `orchestrator_1` | Deleted 903 Drive conflict copies and temp debris, archived legacy root JSONs to `docs/archive/state/` & `manifests/`, moved notebooks/runners, restored `workflows/`, `tools/`, `multi-agent-tui/`, `aasha-studio/` tests, added `.gitattributes` & `.gitignore`. |
| **M2** | Tooling, Script Repair, Server/Test Fixes & Python Packaging | VERIFIED | `orchestrator_2` | Repaired `package.json`, rebuilt `.venv`s (`uv` + `pytest`), removed `src/pytest.py`, added `scripts/lib/python_bin.mjs`, fixed `server.js` per-instance SQLite & Studio PIN handling, synced `sw_cache_manifest.json`, isolated `test_phase_g44`, updated all moved-path callers. |
| **M3** | Agent Orchestration & Cross-IDE Governance Unification | VERIFIED | `orchestrator_1` | Harvested `.agents/agents/*.md` & 29 `.agents/skills/*/SKILL.md`, restored 7 rich `.serena/memories/*.md` with size guard in `scripts/jagiye_maakiran.ts`, hardened `scripts/lint_agents.mjs`, added §11 SSOT governance parity, authored `docs/ORCHESTRATION.md`. |
| **M4** | Persistent Planning SSOT, Onboarding Docs & Dual-Workspace Sync | VERIFIED | `orchestrator_2` | Created `docs/planning/` SSOT + `scripts/reconcile_planning_ssot.mjs` integrated into `verify_ecosystem.mjs` & `verify_sprint_integrity.mjs`, rewrote `README.md`/`ARCHITECTURE.md`/`CONTRIBUTING.md`, rebuilt `graphify-out/graph.json`, cleanly staged all M1–M4 changes in `Downloads` (`aios/v2-bootstrap`, ready for final user/Gate commit), and synchronized `My Drive` to 0 drift via `scripts/sync_workspaces.mjs`. |

---

## Current Focus & Non-Negotiable Invariants

1. **Zero-Token-Bleed Routing**: `ALLOW_PAID_GEMINI_FALLBACK=false`; Laya System 1 pre-router + OpenRouter free tiers handle default workloads (`npm run laya:test`).
2. **Offline Child Bundle Ceiling**: Every child-facing HTML5 module must remain `<= 20,971,520` bytes (`20 MiB`) with `0` external `http://` / `https://` requests.
3. **SSOT Discipline**: Consult `docs/planning/ACTIVE_PLAN.md` and `docs/planning/PROGRESS_LEDGER.json` before planning work; run `node scripts/reconcile_planning_ssot.mjs` after completing milestones. Legacy `docs/archive/state/PC_ANTIGRAVITY_STATE.json` is retired and read-only.
4. **Dual-Workspace Parity**: Keep `Downloads` and `My Drive` synchronized on `aios/v2-bootstrap` and verify via `npm run workspace:sync:verify`.
