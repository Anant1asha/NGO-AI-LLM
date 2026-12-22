# AASHA AIOS v6 — Plain-English Cloud-First Master Plan & Roadmap

**Architecture Principle:** Your local PC is low-power and not always online. Therefore, **Google Colab GPU and Kaggle GPU are the primary online automation, compilation, and testing engines from day one**. The local PC only pulls verified `.delta.jsonl` receipts and approved `.kpack`/HTML5 bundles whenever it is online.

---

## Phase 1 — Activate Online Cloud GPU Workers (Immediate, 15 Minutes)

1. **Add Secrets Once (Zero Hardcoded Tokens):**
   - In **Google Colab → Secrets** (left sidebar key icon) and **Kaggle → Add-ons → Secrets**, add:
     `KAGGLE_USERNAME`, `KAGGLE_KEY`, `N8N_API_KEY`, `N8N_WEBHOOK_URL`, `TELEGRAM_BOT_TOKEN`, `GH_PAT`.
2. **Run Kaggle GPU Factory (Gate 5):**
   - Upload `automation/kaggle/kaggle_v6_unified_automation.ipynb` (with `enable_gpu: true`, `enable_internet: true`, dataset `pavanshrivastav/safe-learning`) and click **Run All**.
   - **What runs online automatically:** Clones `Anant1asha/NGO-AI-LLM` (`aios/v2-bootstrap`), installs `docling`/`pymupdf`/`faster-whisper`/`sqlite-vec`, starts `ollama serve` (`qwen2.5:3b-instruct`, `ALLOW_CLOUD_API_FALLBACK=false`), fetches missing NCERT PDFs from Drive (`1MLTXRMSxMdnODuNwbZ0TVZzmnwGV13it`), compiles HTML5 + `.kpack` v2 (`PENDING_REVIEW`), runs Python unit tests + Teacher-to-Student-to-Impact E2E + `npm run verify`, and saves `kaggle_done.delta.jsonl` + `online_ci_receipt.json`.
3. **Run Colab GPU Worker (Gate 6):**
   - Open `automation/colab/colab_v6_unified_automation.ipynb` on a T4 GPU runtime and click **Run All**.
   - **What runs online automatically:** Mounts `MyDrive/AASHA_AIOS_SYNC`, boots `aios/v2-bootstrap` directly from GitHub if no local PC bundle is present, processes `colab_queue/*.json` and `source_pdfs/`, stages verified `PENDING_REVIEW` artifacts into `HITL_REVIEW_QUEUE/`, runs Cell 5 online CI & E2E tests, writes `colab_done/online_ci_receipt.json`, and pings `N8N_WEBHOOK_URL`.

---

## Phase 2 — Teacher HITL Review & Student PWA Delivery (Week 1)

1. **Teacher Review Queue:** Teachers review staged `PENDING_REVIEW` HTML5 + `.kpack` v2 chapters in `HITL_REVIEW_QUEUE/` (verifying diagrams, Hindi LLE explanations, and answer keys).
2. **Controlled Promotion:** Only approved chapters move to `DEPLOYED` (`POST /api/verified-modules/promote`), enforcing zero unreviewed student exposure.
3. **Offline Student Delivery:** Sync promoted `.kpack` + HTML5 modules to centre devices / Android Student PWA (`verified_modules_hub.js`). Students learn offline, earn TEAS mastery (`M = 0.6*H + 0.4*R`), and queue idempotent Aasha Coins / Eco-Seva / Jal-Seva receipts for automatic replay when connectivity returns.

---

## Phase 3 — Full NCERT Scale-Up & Continuous Online Testing (Weeks 2–4)

1. **Batch Compile All 159 Cached NCERT PDFs on Colab/Kaggle GPU:**
   - Schedule nightly/on-demand runs via n8n webhook + Kaggle/Colab notebooks across Classes 1–12 (Maths, Science/EVS, Social Science, English, Hindi).
2. **Benchmark Local Open-Weight Models on Kaggle GPU:**
   - Measure VRAM, latency, Hindi/English quality, and JSON schema accuracy of `qwen2.5:3b-instruct` vs. `qwen2.5:7b-instruct` on real NCERT chapters; keep `ALLOW_CLOUD_API_FALLBACK=false`.
3. **Lightweight Local PC Sync (Optional / Whenever Online):**
   - Pull `colab_done/*.delta.jsonl` and `online_ci_receipt.json` into local SQLite via idempotent transactional import—never sync live `.db` files through Google Drive.
