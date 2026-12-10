# Contributing to AASHA Learning Ecosystem

## Branching & Pull Requests

- Active integration branch: `aios/v2-bootstrap`
- Production trunk: `master` (subrepos `Aasha-AI` and `aasha-studio` use `main`)
- Never commit secrets, `.env` files, or API keys.

## Mandatory Pre-Commit Checks

Before committing any change, run the unified verification suite from the repository root:

```bash
npm run verify
node scripts/lint_staged_secrets.mjs --staged
```

## Non-Negotiable Product Invariants

1. **Zero External URLs**: Offline HTML5 modules and `Teacher_Facilitator_CoPilot_v5.html` must pass `0` external `http://`/`https://` checks.
2. **20 MiB Per-Chapter Cap**: Child HTML5 files must never exceed `20,971,520` bytes.
3. **Service Worker Merkle Sync**: Any change to precached PWA assets in `Aasha-AI/aasha-student-pwa/` requires updating `Aasha-AI/aasha-student-pwa/src/sw_cache_manifest.json` so `test_phase_fg_offline_pwa_sw_precache.mjs` passes.
