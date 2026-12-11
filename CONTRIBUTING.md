# Contributing to AASHA Learning Ecosystem

## Branching & Workspace Conventions

- **Active integration branch**: `aios/v2-bootstrap`
- **Production trunk**: `master` (subpackages `Aasha-AI` and `aasha-studio` align with `main`)
- **Primary local workspace**: `c:\Users\Ritik\Downloads\NGO AI LLM`
- **Synced secondary workspace**: `c:\Users\Ritik\My Drive\NGO AI LLM`
- **Never commit secrets**: Do not stage `.env`, tokens, cookies, runtime SQLite DBs (`aasha_operational.db`, `Aasha-AI/server/aasha_local.db`), or `router_usage.json`.

---

## Mandatory Pre-Commit & Verification Gates

Run these commands from the repository root before committing:

```bash
npm run verify                  # All 9 ecosystem checks (HTTP, PWA SW, K-12 audit, CoPilot Python & QA, Planning SSOT)
npm run verify:sprint           # 5-pillar static + concurrency (RG-001) + fault (OI-003) + billing (OI-001) checks
npm run test:all                # Aasha-AI + aasha-studio + multi-agent-tui test suites
npm run lint:superbrain         # 1:1 rule parity (.agents/rules <-> .superbrain/rules) and zero !!seq
npm run lint:agents             # Hachi .og roles, .claude/agents, .agents/agents, .agents/skills, agents.json
npm run lint:workflows          # GitHub Actions YAML & secret indirection check
npm run lint:secrets            # Zero-secret staged/tree scan (scripts/lint_staged_secrets.mjs)
npm run planning:reconcile      # Verify docs/planning/ACTIVE_PLAN.md <-> PROGRESS_LEDGER.json parity
npm run workspace:sync:verify   # Verify 0 drift between Downloads and My Drive workspaces
```

---

## Windows Git Staging & Pathspec Rules

On Windows, passing large file lists on the command line triggers `ERROR_FILENAME_EXCED_RANGE`. Always follow `.agents/rules/git_windows_staging_policy.md`:

1. Stage tracked modifications with `git add -u`, directory pathspecs (`git add scripts/ docs/`), or stdin (`git add --pathspec-from-file=-`). Never run `git add .` or `git add -A` blindly.
2. Purge any Google Drive `desktop.ini` files inside `.git/` before Git fetch/merge/commit operations.
3. Scan for conflict markers before committing:
   ```bash
   git grep -n "^<<<<<<< " -- . ':!*.html' ':!*.db' ':!*.gz'
   ```
4. Always run `node scripts/lint_staged_secrets.mjs` before committing.

---

## Persistent Planning SSOT & Dual-Workspace Sync

1. **Before starting milestone work**: Read `docs/planning/ACTIVE_PLAN.md` and `docs/planning/PROGRESS_LEDGER.json`.
2. **After completing a milestone**: Update `docs/planning/ACTIVE_PLAN.md` and `docs/planning/PROGRESS_LEDGER.json`, then run:
   ```bash
   node scripts/reconcile_planning_ssot.mjs --sync
   ```
   *(This updates `PROGRESS_LEDGER.json` metadata and `.serena/memories/active_chunk_context.md` while keeping retired `docs/archive/state/PC_ANTIGRAVITY_STATE.json` untouched.)*
3. **Syncing `Downloads` <-> `My Drive`**:
   ```bash
   node scripts/sync_workspaces.mjs --apply
   node scripts/sync_workspaces.mjs --verify
   ```

---

## Non-Negotiable Product Invariants

1. **Zero External URLs**: Offline HTML5 modules and `Teacher_Facilitator_CoPilot_v5.html` must pass `0` external `http://`/`https://` checks.
2. **20 MiB Per-Chapter Cap**: Child HTML5 files must never exceed `20,971,520` bytes (`20 MiB`).
3. **Service Worker Merkle Sync**: Any change to precached PWA assets in `Aasha-AI/aasha-student-pwa/` requires running `node scripts/sync_sw_cache_manifest.mjs` so `src/sw_cache_manifest.json` stays aligned with `test_phase_fg_offline_pwa_sw_precache.mjs`.
4. **Zero Paid Gemini Bleed**: `ALLOW_PAID_GEMINI_FALLBACK=false` must remain enforced across Laya System 1 and LLM router packages.
