# Serena Memory: conventions
- Ecosystem: AASHA AIOS Autonomous Agent System (`aios/v2-bootstrap`)
- 20 MiB (`20,971,520` B) & 0-URL cap applies strictly to child-delivered `.html` files; centre audio/backup/kit files are exempt.
- Every HTML5 build uses `learn_arena_assembler.py` (5-screen quest, LLE `#aasha-word-panel`, `window.__TEAS_LOG`/`aasha:teas`, `AASHA_PERSEUS`, `AudioContext` SFX, `44x44px` touch targets, `noTemplateLeakage`).
- Always package via `python3 scripts/build_sync_bundle.py` so `.bundle` is embedded in `.zip`.
