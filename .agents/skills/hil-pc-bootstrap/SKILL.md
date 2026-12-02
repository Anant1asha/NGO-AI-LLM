---
name: hil-pc-bootstrap
description: >-
  Checklist and Windows sandbox-aware commands to bootstrap a new/secondary HIL
  workstation for the AASHA ecosystem (Serena, Graphifyy, 9Router, Laya,
  Claude Code, Go, Docker Desktop, and L-Truth QA harness).
---

# HIL Workstation Bootstrap (Windows)

## 1. Sandbox Execution Rule
Run global/network/user-profile installs with `BypassSandbox: true`:
- `uv tool install` / `uv tool list` (`%APPDATA%\uv\tools`)
- `serena` (`%USERPROFILE%\.serena\memories\global`)
- `code --install-extension` (`%USERPROFILE%\.vscode\extensions`)
- `npm install -g`, `winget install`, `9router` daemon/probes, and `ltruth` `npm install`

## 2. Core & Optional Installs
1. **Python / MCP Tools (`uv`)**:
   - `uv tool install serena-agent`
   - `uv tool install graphifyy`
   - `uv tool install "laya[serve]"`
2. **Node / Coding & Local Router**:
   - `npm install -g @anthropic-ai/claude-code 9router`
   - `code --install-extension anthropic.claude-code`
3. **Sub-Project Dependencies**:
   - `cd Aasha-AI\Aasha-AIOS\benchmarks\ltruth; npm install`
4. **Optional System Toolchains (`winget`)**:
   - `winget install --id GoLang.Go -e --accept-package-agreements --accept-source-agreements`
   - `winget install --id Docker.DockerDesktop -e --accept-package-agreements --accept-source-agreements`

## 3. Verification Checklist
- `cd Aasha-AI; npm run admin:status` & `npm run memory:prime`
- `cd Aasha-AI\Aasha-AIOS\benchmarks\ltruth; npm run test:contract`
- `graphify query "openrouter"` (verifies `graphify-out/graph.json`)
- `9router -t -n --host 127.0.0.1 --port 20128` + `Invoke-WebRequest http://127.0.0.1:20128/v1/models`
- `docker info` (after launching Docker Desktop once)
