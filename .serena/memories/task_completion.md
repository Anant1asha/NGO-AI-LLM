# Task Completion Criteria

To declare a chapter, orchestration change, or core engine task complete, the following verification gates must pass:
1. **L-Truth Benchmark**: Run `npm run test:ltruth` (`node Aasha-AI/benchmarks/qa_ltruth_benchmark.js`). Must score 100/100 with 0 spoilers and 0 math-rt collisions.
2. **Ecosystem & Sprint Verification**: Run `npm run verify` and `npm run verify:sprint` (concurrency `RG-001`, fault injection `OI-003`, billing telemetry `OI-001`, zero-secret scan `SEC-002`, rule parity).
3. **Rule, Agent & Workflow Linters**: Run `npm run lint:superbrain`, `npm run lint:agents`, `npm run lint:workflows`, and `npm run lint:secrets`.
4. **Dual-Layer Language Learning Experience (LLE)**: Verify word-level phonics + Hindi translation modals and full sentence-level Hindi translation box toggles (`.hiBtn` -> `.hiBox`).
5. **Scope-Locked Offline Bundle Integrity**: Single-file child HTML5 deliverable must remain strictly <= 20,971,520 bytes (20 MiB) with zero external CDN scripts, remote fonts, or network requests, and mobile viewport bounds (`scrollH <= winH + 5`, touch targets >= 44x44px).
6. **Planning SSOT Reconciliation**: Run `node scripts/reconcile_planning_ssot.mjs` so `docs/planning/ACTIVE_PLAN.md`, `docs/planning/PROGRESS_LEDGER.json`, git HEAD, and `.serena/memories/active_chunk_context.md` stay synchronized without hallucinated progress.
7. **Memory & Graphify Sync**: Run `npm run memory:sync`, `npm run memory:prime`, and `npm run graphify:build` when code/AST changes occur.
