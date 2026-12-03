---
description: >-
  Universal 4-Tier Anti-Bleed API Routing Policy. Governs ALL model API calls across
  interactive chat, VS Code coding tasks, plugin calls, MCP tool invocations,
  and automated pipelines. Gemini paid API is RESERVE-only — not a default,
  not a convenience fallback. Cascade path: Tier 0 (Deterministic Offline & Deep Vectorizer) →
  Tier 1 (OpenRouter free) → Tier 2 (Claude Code) → Tier 3 (Gemini, authorized only).
globs: **/*
alwaysApply: true
---

# Universal 4-Tier Anti-Bleed API Routing Policy

## Decision Tree (Apply Before EVERY API Call)

```
Is offline mode requested (--offline, AASHA_OFFLINE=1, or network/keys unavailable)?
  YES → Tier 0 (Deterministic Offline Synthesizer & Deep Offline Vectorizer). 0 tokens, 0ms latency.
  NO  ↓
Is this task in the explicit Tier 3 authorized list below?
  YES → Use Gemini API (paid). Log usage. Require explicit user authorization.
  NO  ↓
Is this a multi-file code synthesis, chapter HTML generation, TS scripting,
  VS Code / MCP plugin dev, or file edit >200 lines?
  YES → Use Claude Code (Tier 2). Prefer claude-3-5-sonnet or claude-haiku.
  NO  ↓
Route to OpenRouter Free Pool (Tier 1).
  → Rotate: llama-3.1-8b:free → nemotron-3.5:free → gemini-2.0-flash-exp:free
  → 3s mandatory backoff on 429. Max 3 retries.
  → If rate-limited or circuit breaker trips (20s) → auto-fallback to Tier 0. NEVER escalate to Tier 3.
```

---

## Tier 0 — Deterministic Offline Synthesizer & Deep Vectorizer (Method B Foundation)

Route here when:
- `--offline` flag is passed to `python -m aasha.cli` or `run_pipeline.ps1`
- `AASHA_OFFLINE=1` is set in the runtime environment
- OpenRouter free pool returns 429 rate limits or circuit-breaker trips
- Ingesting scanned PDFs with non-text raster drawings, geometric sketches, or handwriting without network access

**Capabilities**:
- `DeepOfflineVectorizer`: PyMuPDF native vector drawing extraction (`get_drawings()`), Pillow adaptive stroke thresholding, geometric diagram classification (`number_line`, `balance_scale`, `geometric_circle`, `coordinate_graph`), and topological glyph OCR.
- `OfflineSynthesizer`: 3–5 core concept generation, worked examples, 0-spoiler assessments with 4-tier progressive hints ($H_1 \to H_4$), and local bilingual Hindi dictionary DB lookup (`aasha_dictionary_db.json`).
- Auto-scrubbing of distractor misconception answer leaks (`sanitize_spec_misconceptions`).

---

## Tier 1 — OpenRouter Free Pool (Default for ALL Routine Work)

Route here first for:

- All interactive chat replies and clarifications
- File reading, grepping, listing directories, status checks
- Simple code edits or patches under 200 lines
- Registry queries (`registry.json`, `graphify-out/`)
- Admin commands (`npm run admin:status`, `npm run admin:match`)
- Plugin and MCP tool result summarization
- Math insulation runs (`math_insulator.ts`) and small JSON transforms
- LaTeX rendering checks, YAML contract validation

**Approved free models** (rotate in order on failure):

```
meta-llama/llama-3.1-8b-instruct:free
nvidia/nemotron-3.5-lightning:free
google/gemini-2.0-flash-exp:free
```

**Rate limit handling**: 3-second backoff on 429, max 3 retries, then escalate to Tier 2.

---

## Tier 2 — OpenRouter Free Coding Pool / Claude Code (Coding Agent Tasks)

Route here for:

- Any file creation or multi-file refactoring
- Chapter HTML generation (simulation + assessment content)
- TypeScript / Node.js script generation and debugging
- `packages/`, `benchmarks/`, `scripts/` development in Aasha-AI
- VS Code extension, MCP server, OpenRouter adapter development
- CDP browser automation scripts
- Any Tier 1 task that has failed 3x on 429

**Default Model Pool (0 Cost via OpenRouter)**:

```
qwen/qwen-2.5-coder-32b-instruct:free
nvidia/nemotron-3.5-lightning:free
google/gemini-2.0-flash-exp:free
meta-llama/llama-3.1-8b-instruct:free
```

*Note*: No paid Anthropic key is required. Uses 3-key OpenRouter rotation (`OPENROUTER_API_KEY`, `OPENROUTER_API_KEY_2`, `OPENROUTER_API_KEY_3`) for 3x rate limit capacity.

---

## Tier 3 — Gemini API Reserve (Explicit Authorization Required)

**This is STRICTLY reserved for the following tasks ONLY:**

1. Textbook PDF multimodal vision ingestion (>10 pages, structured JSON extraction)
2. Full-chapter long-context synthesis requiring >100K token context window
3. Final Dual-Benchmark L-Truth + CDP certification run (authorized by Super Admin)
4. Tasks explicitly authorized by user with the `/boost` slash command

**NEVER use Gemini paid API for:**

- Routine chat, file reads, grep, status checks
- Simple code edits under 200 lines
- Registry lookups, foundation match reports
- Plugin/MCP status checks, admin commands
- Any task covered by Tier 1 or Tier 2

`ALLOW_PAID_GEMINI_FALLBACK=false` must remain set in `Aasha-AI/.env` at ALL times.

---

## System Instructions & Structured JSON Protocol

All model requests (across Tier 1, Tier 2, and Tier 3) MUST:

1. **Pass Explicit System Instructions**: Include system prompts defining strict role boundaries, truth-seeking reasoning constraints, and output format requirements to eliminate hallucinations.
2. **Enforce JSON Schema Verification**: Validate generated JSON outputs (`ContextBus.validateOutput()`) before persisting to codebase files.

---

## Serena, Graphify & Local Memory Protocol (Default Local Memory)

1. **Serena Default Local Memory First**: Subagents and agents MUST query Serena MCP memories (`.serena/memories/` via `read_memory`) and local Graphify AST subgraphs (`graphify-out/graph.json`) before making external model context queries.
2. **Zero-Bleed Memory Sharing**: Share state, rules, and memory across agent turns using persistent local Serena memories (`.serena/memories/`) and local episodic stores (`.scratch/mem0_store.json`, `aasha_operational.db`) to eliminate redundant API token overhead.

---

## Cascade Rules (Strict — No Exceptions)

| From | To | Trigger |
|---|---|---|
| Tier 1 → Tier 2 | OpenRouter Free Coding Pool | Code task, 3x 429 retries, or edit >200 lines |
| Tier 2 → Tier 3 | Gemini (authorized) | `/boost` command OR explicit PDF ingestion task ONLY |
| Tier 1 → Tier 3 | **PROHIBITED** | Never skip directly to paid Gemini |
| Any → Tier 3 (auto) | **PROHIBITED** | Never automatic fallback to Gemini paid on any error |

---

## 4. 9Router Gateway Resilience & Local Proxy Invariant

When routing through 9Router (local port 20128) as the primary zero-bleed gateway:

1. **Local Proxy Key Hygiene**: Local proxy keys (such as `sk-d672920e9d3d1993-...` issued by `http://localhost:20128/dashboard`) must reside exclusively in `.env` (git-ignored). Never hardcode proxy keys as fallback defaults in source code.
2. **Placeholder Sanitization**: Default template strings (e.g. `YOUR_9ROUTER_API_KEY_HERE`, `placeholder`) must be stripped before sending requests so unauthenticated proxies receive clean anonymous requests.
3. **Gateway-Level Fast-Fail Circuit Breaker**:
   - If 9Router returns HTTP 401/403 or connection is refused (`ECONNREFUSED`), the router must NOT retry other models in the pool.
   - It must log an actionable developer warning and immediately cascade to Tier 1 OpenRouter free models without delay.
4. **Dual-Root `.env` Resolution**: In multi-root workspaces, router modules must load both `process.cwd()/.env` and package-level `Aasha-AI/.env` so keys are available regardless of execution root.

---

## 5. Live USD Billing Telemetry & High-Worth Task Authorization (OI-001)

1. **Explicit High-Worth Task Authorization**:
   - Generic fallback to paid Gemini API remains strictly blocked (`ALLOW_PAID_GEMINI_FALLBACK=false`) to prevent routine error leakage. Zero automatic fallback from Tier 0, Tier 1, or Tier 2 errors/429s is permitted.
   - Paid Gemini (Tier 3) is reserved for explicit `high_level_coding` / high-worth tasks (`high_level_coding`, `high_worth_coding`, `coding`, `complex_refactor`, `pdf_ingestion`) authorized via `GEMINI_RESERVE_TASKS` in `Aasha-AI/.env`.
   - Billing tests (`test_billing_observability_and_gemini_authorization.ts`) must validate against the real `Aasha-AI/.env` rather than masking `GEMINI_RESERVE_TASKS` or `ALLOW_PAID_GEMINI_FALLBACK` in-process.
   - When a task carries an authorized `taskType`, the router permits direct dispatch to Gemini 2.0 Flash / Pro as an intentional high-capacity engine.

2. **Real-Time USD Spend Ledger & Daily Hard Ceiling**:
   - All router interactions record estimated USD costs in `router_usage.json` based on blended token pricing ($0.0000002/token for Gemini Flash).
   - Enforce a scalable daily spend ceiling (`MAX_DAILY_USD_SPEND`, default `$10.00` / 50,000,000 tokens) supporting multi-chapter batch synthesis.
   - If cumulative daily dollar spend reaches the cap, an automated `BILLING TELEMETRY GUARD` circuit breaker trips immediately, preventing runaway provider charges.

3. **3-Key Multimodal Free Pool Rotation**:
   - Multimodal and vision extraction tasks must rotate round-robin across all 3 OpenRouter keys (`openrouter`, `openrouter2`, `openrouter3`) before cascading to Gemini reserves.
   - Free multimodal models (`google/gemini-2.0-flash-exp:free`, `nvidia/nemotron-3.5-super-vl:free`) provide 0-cost ingestion as the primary highway.

---

## 6. Zero Local Model Weight Bloat & Unified 9Router Multimodal Invariant

1. **Strict Exclusion of Heavy Local Model Weights**:
   - Multi-gigabyte GGUF model runtimes (including **Ollama**, **llama.cpp**, **vLLM**, and **LiteLLM Proxy**) are strictly prohibited on developer workstations due to host RAM (4–8 GB) and disk storage limits.
   - Agents and subagents must never prompt the user to install or download GGUF model weights.

2. **Unified 9Router Local Gateway**:
   - The sole authorized local proxy is **9Router** (`http://127.0.0.1:20128`), consuming **<30 MB RAM** and **0 bytes of model disk storage**.
   - Unifies text reasoning, coding, and **multimodal vision** into an integrated, zero-breakage auto-switching pool:
     - **Multimodal Vision Routing**: Automatically routes textbook diagram and image vision extraction requests across free multimodal models (`google/gemini-2.0-flash-exp:free`, `nvidia/nemotron-3.5-super-vl:free`).
     - **Coding & Synthesis Routing**: Automatically routes code generation to free coding models (`qwen/qwen-2.5-coder-32b-instruct:free`).
     - **Routine Reasoning**: Routes routine turns to Tier 1 free pool (`meta-llama/llama-3.1-8b-instruct:free`, `nvidia/nemotron-3.5-lightning:free`).
   - Rotates transparently across the 3 OpenRouter API keys (`OPENROUTER_API_KEY`, `OPENROUTER_API_KEY_2`, `OPENROUTER_API_KEY_3`) with 3s backoff on 429, guaranteeing that text, code, and multimodal tasks execute concurrently without rate limit stalls, crashes, or breaking.

---

## Enforcement

This rule applies to:

- The Antigravity orchestrator agent
- All subagents spawned via `invoke_subagent`
- All `run_command` calls invoking LLM APIs
- All pipeline scripts in `Aasha-AI/` and `packages/`
- All MCP tool calls that hit external LLM endpoints
