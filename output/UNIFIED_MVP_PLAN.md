# Unified MVP Plan — Annanth Aasha Learning Ecosystem (AASHA AIOS)

**Status**: Active Execution  
**Canonical Root**: [AGENTS.md](file:///c:/Users/Ritik/My%20Drive/NGO%20AI%20LLM/AGENTS.md) | [startup.md](file:///c:/Users/Ritik/My%20Drive/NGO%20AI%20LLM/startup.md) | [CANONICAL_CONTRACT_REGISTER.md](file:///c:/Users/Ritik/My%20Drive/NGO%20AI%20LLM/CANONICAL_CONTRACT_REGISTER.md)

---

## 1. Mission & Product Scope
AASHA AIOS is an offline-first **Universal Learning Compiler** that transforms K–12 schoolbooks (NCERT, CBSE, ICSE, State Boards) into interactive, gamified, single-file HTML5 learning experiences ($\le 20\text{ MiB}$, zero CDN, $\ge 44 \times 44\text{px}$ mobile touch targets).

## 2. Four-Phase Execution Roadmap
1. **Phase 1 — Workspace, Memory & Environment Integrity**:
   - Keep Serena local memories (`.serena/memories/*.md`) aligned with `mem:*` keys via `npm run memory:prime`.
   - Maintain clean workspace-relative references across `AGENTS.md`, `startup.md`, and `CANONICAL_CONTRACT_REGISTER.md`.
2. **Phase 2 — Strict 4-Tier Zero-Token Bleed & Laya Routing**:
   - **Tier 0**: Deterministic offline path (`DeepOfflineVectorizer`, local heuristics, completion cache).
   - **Tier 1**: OpenRouter free pool (`llama-3.1-8b-instruct:free`, `nemotron-3.5-lightning:free`, `gemini-2.0-flash-exp:free`).
   - **Tier 2**: Claude Code / free coding pool (`qwen-2.5-coder-32b-instruct:free`).
   - **Tier 3**: Paid Gemini strictly whitelisted for explicit `high_level_coding` tasks only (`ALLOW_PAID_GEMINI_FALLBACK=false`, zero automatic fallback).
3. **Phase 3 — 4-Layer LLE (Language Learning Experience)**:
   - Layer 1: Word tap-gloss & script phonics (`hi`, `ta`, `te`, `mr`, `bn`).
   - Layer 2: Sentence / concept-level bilingual toggle (`EN` $\leftrightarrow$ `Local`).
   - Layer 3: Colloquial / Hinglish bridge for everyday comprehension.
   - Layer 4: Offline Web Speech / procedural audio pronunciation + `MathInsulator` protection.
4. **Phase 4 — Adaptive Hybrid Visuals & Open-Source Harvesting**:
   - Preserve and reuse populated local libraries in `external_sources/` (e.g., KingsMath, CinePhysicsHQ, etc.) and `assets/cdn/interactives/` (`AVR-P301..P4xx`).
   - Vendor offline MIT/Apache-2.0 visual engines (`Three.js`, `Matter.js`, `JSXGraph`, `p5.js`, `KaTeX`, `Chart.js`) in `assets/cdn/vendor/`.
   - Expand harvesting & cleanroom adaptation of proven open-source STEM simulations, graphics, and raw codebases (PhET, Khan Academy / Perseus, GeoGebra, etc.) into `<aasha-sim>` adapters in `Aasha-AI/experience_registry/registry.json`.
