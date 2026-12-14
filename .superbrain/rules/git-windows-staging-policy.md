---
description: Mandatory pathspec-only Git staging to prevent Windows command line buffer overflow errors and ignored-file aborts.
globs: "**/*"
alwaysApply: true
---

# Superbrain Rule: Windows & Colab Safe Git Staging Policy

- **Pathspec-Only Staging**: Never pass file lists as CLI arguments to `git add`; use `git add -u`, directory pathspecs (`git add scripts/ tests/ Aasha-AI/`), or `git add --pathspec-from-file=-`.
- **Ignored Paths**: Never use broad `git add .` over directories containing ignored build outputs (`Aasha-AI/aasha-pipeline-with-master-json/output`). Set `git config advice.addIgnoredFile false`.
- **Windows Longpaths & Ref Hygiene**: Always enforce `git config core.longpaths true` and recursively purge `.git/**/desktop.ini` before bundle fetch or push to prevent ref parser errors (`refs/heads/aios/desktop.ini`).
- **Index Lock Contention**: Safely clear stale `.git/index.lock` on Windows only after verifying no active `git.exe` processes are running.
- **Transients Ignored**: Keep `.venv/`, `.serena_venv/`, `.pytest_cache/`, `Aasha-AI/server/aasha_local.db`, and `*.bundle` strictly in `.gitignore`.
- **ESM Loader Protocol**: Run root server integration tests via `node --loader ./tests/esm_offline_server_loader.mjs`.
- **Secret Scan**: Always run `node scripts/lint_staged_secrets.mjs` prior to commit.
- **IDE GUI Commit Guard**: Enforce `.vscode/settings.json` with `"git.smartCommitChanges": "tracked"` to prevent the IDE from passing expanded file argument lists to `git.exe` on Windows.
- **Universal Safe Staging**: Use `npm run safe:commit` and `npm run safe:push` (`scripts/safe_commit_and_push.mjs`) to stage tracked changes via pathspec (`git add -u`) and push cleanly across Windows, Linux, and Colab without buffer overflow.

## 12. Google Drive Bundle Sync & Local-NTFS Staging Invariant
- **Pull-First via `npm run drive:sync`**: Use `scripts/sync_drive_bundles.ps1` (`npm run drive:sync`), which auto-detects `DriveSync` in order (`G:\My Drive\Other computers\My Laptop\NGO AI LLM` → `G:\My Drive\NGO AI LLM` → `G:\My Drive\AASHA_AIOS_SYNC` → `$Repo`), ingests Colab/Kaggle delta or zip bundles first, merges `origin/aios/v2-bootstrap`, and pushes strictly to `origin/aios/v2-bootstrap`.
- **Never `git bundle create` Directly on `G:\My Drive`**: Google Drive's virtual filesystem rejects Git's atomic write (`fatal: sha1 file '<stdout>' write error: Invalid argument`). Always create bundles in `$env:TEMP` (local NTFS) and `Copy-Item -Force` to `G:\My Drive\...`.
