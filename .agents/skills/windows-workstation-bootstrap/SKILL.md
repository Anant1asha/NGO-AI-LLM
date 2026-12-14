---
name: windows-workstation-bootstrap
description: >-
  Use this skill when onboarding a new Windows workstation (e.g., Workstation D),
  restoring missing local CLI/MCP tools (pnpm, uv, serena-agent, graphify-cli),
  sanitizing git remotes, or making local servers like AASHA Studio persist across restarts.
---

# Windows Workstation Bootstrap & Persistence

## 1. Core CLI & `uv` Toolchain
1. Ensure `pnpm` is installed globally (`npm install -g pnpm`) and VS Code `bin` + `%USERPROFILE%\.local\bin` are on User `PATH`.
2. Install `graphify-cli` and `serena-agent` via `uv tool install <pkg>` (uses `uv`-managed Python with `pip` even if system `python` lacks `pip`).
3. Initialize Serena (`serena init`), set `agent_interface: tools`, and register the workspace path in `%USERPROFILE%\.serena\serena_config.yml`.
4. Register `serena` in `~/.gemini/config/mcp_config.json` (`start-mcp-server --project-from-cwd`) and remove unused/broken servers (e.g., `gopls-mcp-server` if `go` is not installed).

## 2. Dynamic Paths & Git Security
1. Replace any hardcoded user paths (e.g., `C:\Users\admin\...`) in `.ps1` scripts with `$PSScriptRoot\..`.
2. Check `git remote -v` in all repos (`NGO-AI-LLM`, `Aasha-AI`, `aasha-studio`) and scrub any embedded `x-access-token:` / `github_pat_...` credentials from `origin` URLs (`git remote set-url origin https://github.com/Anant1asha/<repo>.git`). Embedded tokens in `.git/config` bypass Windows Credential Manager (`manager`) and cause `Invalid username or token` errors even on **public** repos (public only allows unauthenticated reads, never `git push`). Check `cmdkey /list | Select-String "github"` and test with `git push --dry-run` first; only run `gh auth login --hostname github.com --git-protocol https --web` and `gh auth setup-git` if `git:https://github.com` is missing or rejected.
3. Enable `git config --global core.longpaths true` and `git config --global advice.addIgnoredFile false`.
4. Purge both `desktop.ini` and Google Drive conflict ref files (`*(*)*`) inside `.git/refs/` across root and nested repos (`Aasha-AI/.git`, `aasha-studio/.git`).
5. When running `git push` from non-interactive agent shells, set `$env:GIT_TERMINAL_PROMPT="0"` and `$env:GCM_INTERACTIVE="never"` so missing credentials fail immediately (`exit 128`) instead of hanging.

## 3. Persistent Local Server (`AASHA Studio` on `:3888`)
1. Link `@aasha/cli` globally (`npm link` in `aasha-studio/apps/cli`) so `aasha studio` works from any directory.
2. Support `--no-open` and graceful `EADDRINUSE` handling for background launches.
3. Place a hidden `.vbs` launcher in `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\` running `node.exe ... aasha.js studio --no-open` so `http://localhost:3888/` survives PC reboots and agent server restarts.

## 4. Verification
- Run `npm run memory:prime`, `node test_orchestration_ecosystem.js`, and `Invoke-WebRequest http://localhost:3888/`.

## 5. Pulling `aios/v2-bootstrap` Bundles on Windows
1. **Acquire & Verify**:
   - If a pasted command references another workstation's profile path (e.g., `C:\Users\admin\Downloads\NGO AI LLM`), verify with `Test-Path` and map to `%USERPROFILE%\Downloads\NGO AI LLM` before running.
   - Check Google Drive for Desktop's synced computer folder first (`H:\Other computers\My Laptop\NGO AI LLM\` or `G:\Other computers\My Laptop\NGO AI LLM\`) for the latest `aasha_aios_v2_bootstrap_delta_<sha>.bundle` before asking the user to manually download `.zip` files. Never sync live `.git/` folders over Google Drive.
   - If `gdrive` fails with `exebox: creating sandbox: CreateProcessSecurityEnvironment: The filename or extension is too long..`, do not bypass `gdrive` auth/sandbox; run local `git`/PowerShell commands with `BypassSandbox: true` (when authorized) or extract `aasha_aios_v2_bootstrap_full.bundle` from `%USERPROFILE%\Downloads\aasha_aios_v2_bootstrap_bundle*.zip` into an isolated scratch path (`System.IO.Compression.ZipFile`).
   - Always run `git bundle list-heads <bundle>` and `git -C <repo> bundle verify <bundle>`. If a delta bundle fails with `Repository lacks these prerequisite commits`, sort `aasha_aios_v2_bootstrap_delta_*.bundle` by `LastWriteTime`, run `git bundle verify` to find the **latest bundle that reports `okay`**, and `git fetch` only from that bundle forward in chronological order into `refs/remotes/bundle/aios-v2-bootstrap` (or use `aasha_aios_v2_bootstrap_full.bundle`).
2. **Safe Fetch & Merge (Checked-Out / Diverged Branch)**:
   - Purge `.git/**/desktop.ini`, `.git/refs/**/*(*)*`, and stale `.git/index.lock` (only when no `git` process is running).
   - Create a backup branch (`git branch -f backup/pre-pull-<sha> HEAD`) and stash local edits (`git stash push -m "pre-pull-<sha>"`).
   - Fetch into a remote tracking ref rather than the checked-out branch:
     `git fetch "<bundle>" "+refs/heads/aios/v2-bootstrap:refs/remotes/bundle/aios-v2-bootstrap"`
   - Fast-forward (`git merge --ff-only refs/remotes/bundle/aios-v2-bootstrap`) or merge (`git merge --no-edit refs/remotes/bundle/aios-v2-bootstrap`). For generated state/report/manifest files, resolve individually with `--theirs` (`git checkout --theirs -- "<file>"; git add -- "<file>"`); for source files (e.g., `Aasha-AI/server/server.js`), inspect `git show bundle/aios-v2-bootstrap:<file>` around conflicts so both local security guards/headers and incoming SQLite/route changes are preserved.
3. **Stash Restoration & Verification**:
   - Re-apply `git stash pop` only if the stashed changes are intentional edits; if a secondary mirror had pre-existing deletions of core files (`.gitignore`, `package.json`, `.serena/memories/*`), leave `stash@{0}` unpopped.
   - Verify `git merge-base --is-ancestor <target_sha> HEAD`, zero conflict markers (`git grep -n "^<<<<<<< " -- . ":!*.html" ":!*.db" ":!*.gz"`), and syntax (`node --check` / `JSON.parse`) on resolved files.
4. **Multi-Repo Trunk & `SEC-001` Branch Protection**:
   - `Anant1asha/NGO-AI-LLM` uses **`master`** as its trunk (checked by `.github/workflows/deploy-production.yml`), whereas nested `Anant1asha/Aasha-AI` and `Anant1asha/aasha-studio` use **`main`**. Never push `aios/v2-bootstrap:main` to `NGO-AI-LLM`.
   - Local `.git/hooks/pre-push` enforces `[SEC-001/BRANCH-PROTECTION-VIOLATION]`: automated agent pushes must target `aios/v2-bootstrap` only; never bypass pre-push hooks.

## 6. Isolated Python Test Execution (`uv` & `unittest`)
1. **Stale `.venv` / Missing `pytest`**: If `Aasha-AI/aasha-pipeline-with-master-json/.venv` points to a missing user profile (e.g., `C:\Users\admin\...`) or `pytest` is unavailable in the default `python`, run focused `pytest` suites ephemerally via `uv`:
   ```powershell
   $env:PYTHONPATH="<repo_root>\Aasha-AI\aasha-pipeline-with-master-json\src"
   uv run --with pytest --with tenacity pytest -v "<repo_root>\Aasha-AI\aasha-pipeline-with-master-json\tests\test_llm_adapter.py"
   ```
2. **Root `unittest` Suites**: Run `unittest` modules from `<repo_root>` using dotted module paths (not file paths) with `PYTHONPATH` set to `src`:
   ```powershell
   Set-Location "<repo_root>"; $env:PYTHONPATH="<repo_root>\src"
   python -m unittest tests.test_book_to_html_compiler tests.test_phase_e_13chapter_learn_arena_batch -v
   ```

## 7. Windows Python Subprocess, Clean-Checkout & Pyrefly Invariants
1. **Use `sys.executable`, never `"python3"`**: On Windows, `subprocess.run(["python3", ...])` resolves to the Microsoft Store app-execution alias stub and fails. Always invoke in-repo Python subprocesses (`py_compile`, helper scripts) with `sys.executable`.
2. **Clean-Checkout Hachi `.og` Resolution**: `vendor_cache/hachi/hachi-main` is untracked and absent on clean checkouts. Bridges and tests must resolve `packages/hachi/src` and tracked `.og` fixtures (`packages/hachi/tests/fixtures`, `packages/hachi/spec/conformance/fixtures`, `packages/hachi/src/hachi/default_skills`) as primary/fallback paths.
3. **Dual-Root `aasha` & Pyrefly (`pyrefly.toml`)**: `src/aasha/__init__.py` extends `__path__` dynamically at runtime to `Aasha-AI/aasha-pipeline-with-master-json/src/aasha`, which static analyzers do not execute. Keep root `pyrefly.toml` (`search-path` + active `python-interpreter-path`) and use `# pyrefly: ignore[missing-import]` on intentional cross-root runtime imports.
4. **SQLite Test Upsert Hygiene**: When tests `ALTER TABLE` an existing SQLite database (e.g., `teas_content.db`), do not gate `INSERT ... ON CONFLICT DO UPDATE` behind the column-existence check, and always supply all `NOT NULL` columns (`file_name`, `domain`, `size_bytes`, `sha256`).
