# Serena Memory: tech_stack
- Ecosystem: AASHA AIOS Autonomous Agent System (`aios/v2-bootstrap`)
- Backend: Node Fastify (`Aasha-AI/server/server.js`) + SQLite (`aasha_operational.db`) + Python orchestrator (`src/aasha/orchestrator/`)
- Frontend: Student PWA (`Aasha-AI/aasha-student-pwa/src/app.js`), Offline Arena HTML5 (`aasha-arena-template.html` + `JSXGraph`/`Matter.js`/`Three.js`)
- Core Runtimes: Node.js 22/24, Python 3.11+ (`uv` managed)
- Governed Multi-Agent Engine: Hachi (`packages/hachi/.venv`) + ObjectGraph (`.og`) + `scripts/hachi_bridge.mjs`
- Protocol: Model Context Protocol (MCP 2.x MCPServer stdio)
- Gates: `scripts/verify-gate.mjs`, `scripts/lint_staged_secrets.mjs`, `scripts/aasha_continuous_loop.mjs`, `scripts/build_sync_bundle.py`
