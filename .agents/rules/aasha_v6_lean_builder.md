---
trigger: always_on
description: >-
  AASHA AIOS v6.0.0 Lean Builder invariants: 5-stage lean compiler, .kpack (<=15 MiB)
  contract, STRICT_MANUAL_PENDING_REVIEW gate, 2-plane Cloud GPU + PC Git Sync topology,
  and anti-slop git guards on aios/v2-bootstrap.
globs: "**/*"
---

# AASHA AIOS v6.0.0 Lean Builder Invariants

1. **5-Stage Lean Pipeline (Legacy 16-Stage Deprecated)**:
   - `STAGE_1_INGEST_AND_POLICY_LOCK` → `STAGE_2_PEDAGOGICAL_AND_LLE_SYNTHESIS` → `STAGE_3_MULTI_INTERACTIVE_HARVEST` → `STAGE_4_SELF_HEALING_QA_GATES` → `STAGE_5_STRICT_ADMIN_RELEASE_AND_DELTA_SYNC`.
   - Never run the legacy 16-stage reporting loop or generate empty `VERIFICATION_REPORT` / `PROGRESS_LEDGER` commits.

2. **`.kpack` v2 Contract**:
   - Hard size ceiling: `<= 15,728,640` bytes (15 MiB).
   - 2–4 interactives per chapter (`90%` certified `Aasha-AI/experience_registry/registry.json` reuse, `10%` conditional `CHIEF_RESEARCHER` sandbox fallback with external URLs stripped and DOM-verified).
   - `zero_external_urls: true`, `60% EN / 40% HI` with `__AASHA_MATH_X__` insulation, TEAS mastery `M = 0.6 * H + 0.4 * R`.
   - **Strict Manual Admin Gate**: Never auto-flip `release_status` from `PENDING_REVIEW` to `RELEASED`.

3. **2-Plane Topology & Verification**:
   - Windows PC acts strictly as the lightweight Sync & Code-Hardening Bridge (`G:\My Drive\AASHA_AIOS_SYNC` + `HITL_REVIEW_QUEUE` → `origin/aios/v2-bootstrap`).
   - Verify compiler/runtime changes with `node scripts/verify-gate.mjs` (`--kpack` and HTML5 modes) before staging.
   - Always set `maxBuffer: 64 * 1024 * 1024` on `execFileSync` / `spawnSync` calls in 5-stage compiler scripts to prevent `ENOBUFS` on large textbook PDFs.

4. **Anti-Slop & Branch Guards**:
   - Block protected branches (`main`, `master`, `HEAD`, `production`, `release`); target `aios/v2-bootstrap`.
   - Enforce `evaluateZeroNoOpDiff` and forbid markdown-only commits.
