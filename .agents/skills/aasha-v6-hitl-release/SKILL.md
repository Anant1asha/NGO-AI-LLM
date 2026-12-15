---
name: aasha-v6-hitl-release
description: >-
  Actionable runbook for AASHA AIOS v6.0.0: 5-stage lean .kpack compilation,
  verify-gate.mjs --kpack QA, HITL Admin Release Gatekeeper (hitl:list / hitl:approve),
  and safe Drive .bundle export on aios/v2-bootstrap.
---

# AASHA AIOS v6.0.0 HITL Release & Bundle Runbook

## 1. Compile & Verify `.kpack` (<= 15 MiB)
- Run `npm run compile:kpack` (or `node scripts/aasha_lean_5stage_compiler.mjs`).
- Verify any `.kpack` bundle:
  `node scripts/verify-gate.mjs --kpack <path/to/chapter.kpack>`

## 2. HITL Admin Release Gate (Option B)
- List pending `.review_manifest.json` items in `HITL_REVIEW_QUEUE/`:
  `npm run hitl:list`
- Approve & sign a chapter (`PENDING_REVIEW` -> `RELEASED` in SQLite `chapter_meta`):
  `npm run hitl:approve -- <CHAPTER_ID>`

## 3. Safe Commit & Drive `.bundle` Export
- Stage via explicit pathspecs (`git add scripts/ src/aasha/compiler/ package.json`), never `git add .`.
- Scan secrets: `node scripts/lint_staged_secrets.mjs`
- Commit to `aios/v2-bootstrap`.
- Create & verify `.bundle` in `$env:TEMP` (never directly on `G:\My Drive`), then copy to `G:\My Drive\AASHA_AIOS_SYNC\aasha_aios_v2_bootstrap_v6_lean.bundle`.
