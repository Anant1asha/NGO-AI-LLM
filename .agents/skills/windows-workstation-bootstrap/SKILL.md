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
2. Check `git remote -v` in all repos and scrub any embedded `github_pat_...` tokens from `origin` URLs.
3. Enable `git config --global core.longpaths true`.

## 3. Persistent Local Server (`AASHA Studio` on `:3888`)
1. Link `@aasha/cli` globally (`npm link` in `aasha-studio/apps/cli`) so `aasha studio` works from any directory.
2. Support `--no-open` and graceful `EADDRINUSE` handling for background launches.
3. Place a hidden `.vbs` launcher in `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\` running `node.exe ... aasha.js studio --no-open` so `http://localhost:3888/` survives PC reboots and agent server restarts.

## 4. Verification
- Run `npm run memory:prime`, `node test_orchestration_ecosystem.js`, and `Invoke-WebRequest http://localhost:3888/`.

## 5. Pulling `aios/v2-bootstrap` Bundles on Windows
1. **Acquire & Verify**:
   - If `gdrive` fails with `exebox: creating sandbox: CreateProcessSecurityEnvironment: The filename or extension is too long..`, do not bypass `gdrive` auth/sandbox; ask the user to download `aasha_aios_v2_bootstrap_bundle*.zip` to `%USERPROFILE%\Downloads\` and run local `git`/PowerShell commands with `BypassSandbox: true`.
   - Extract `aasha_aios_v2_bootstrap_full.bundle` from the newest `.zip` into an isolated scratch path (`System.IO.Compression.ZipFile`) so older extracted bundles aren't confused with newer ones.
   - Always run `git bundle list-heads <bundle>` and `git -C <repo> bundle verify <bundle>`. If a delta bundle fails missing-prerequisite checks, use `aasha_aios_v2_bootstrap_full.bundle` instead.
2. **Safe Fetch & Merge (Checked-Out / Diverged Branch)**:
   - Purge `.git/**/desktop.ini` and stale `.git/index.lock` (only when no `git` process is running).
   - Create a backup branch (`git branch -f backup/pre-pull-<sha> HEAD`) and stash local edits (`git stash push -m "pre-pull-<sha>"`).
   - Fetch into a remote tracking ref rather than the checked-out branch:
     `git fetch "<bundle>" "+refs/heads/aios/v2-bootstrap:refs/remotes/bundle/aios-v2-bootstrap"`
   - Fast-forward (`git merge --ff-only refs/remotes/bundle/aios-v2-bootstrap`) or merge (`git merge --no-edit refs/remotes/bundle/aios-v2-bootstrap`), resolving any conflicts individually (`git checkout --theirs -- "<file>"; git add -- "<file>"`).
3. **Stash Restoration & Verification**:
   - Re-apply `git stash pop` only if the stashed changes are intentional edits; if a secondary mirror had pre-existing deletions of core files (`.gitignore`, `package.json`, `.serena/memories/*`), leave `stash@{0}` unpopped.
   - Verify `git merge-base --is-ancestor <target_sha> HEAD`, zero conflict markers (`git grep -n "^<<<<<<< " -- . ":!*.html" ":!*.db" ":!*.gz"`), and syntax (`node --check` / `JSON.parse`) on resolved files.
