# Serena Memory: learned_lessons (Compounded)
1. **No Template Leakage**: Replace `Maths · Class 8 · Ch 11` and `<title>` in `aasha-arena-template.html`; enforce `noTemplateLeakage` in `scripts/verify-gate.mjs`.
2. **20 MiB Child-HTML-Only**: Apply `<= 20,971,520` B and `0` external URLs strictly to child `.html` outputs; exempt centre audio packs, USB/SD snapshots, non-HTML cold-boot kits, and delta packets.
3. **Prototype-Grade UX**: Ship 5-Screen Quest + Mission Map, 8-Layer LLE `#aasha-word-panel` phonics, `window.AASHA_TLN` + `window.__TEAS_LOG`/`aasha:teas`, `AudioContext` SFX, `44x44px` touch targets, `#aasha-chapter-sim-canvas`, `H1->H4` hints + zero-spoiler `m_en`/`m_hi`, and `Perseus` `numeric-input` + offline math.
4. **Windows & Test-Shim Safety**: Use `pathToFileURL`, `fileURLToPath`, `shutil.copytree` fallback for `symlink_to`, and `typeof reply.type === 'function'` guards in `server.js`.
5. **Sync Bundle Integrity**: Always package via `python3 scripts/build_sync_bundle.py` so `aasha_aios_v2_bootstrap_full.bundle` (`git bundle verify` OK) is embedded inside `aasha_aios_v2_bootstrap_bundle.zip`.
6. **Top-to-Bottom Swarm**: Load/update persistent memory first; dispatch independent work to disposable `invoke_subagent` workers in parallel.
