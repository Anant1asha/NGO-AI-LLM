# AASHA AIOS v6 — Plain-English Master Status

**Baseline Commit:** `4462de2` (branch `aios/v2-bootstrap`, repo `Anant1asha/NGO-AI-LLM`)  
**Last Verified:** 2026-12-22  
**Overall Certification:** **CONDITIONAL** (Local & E2E gates **PASS**; live cloud GPU runs on Colab & Kaggle ready and awaiting Secrets)

---

## 1. What Works Today (Verified With Real NCERT Textbooks)

Everything below has been executed and verified against real textbook PDFs, real SQLite storage, and real offline HTML5 + `.kpack` v2 outputs—not mock reports.

| Capability | Status | Plain-English Proof |
| :--- | :---: | :--- |
| **Textbook PDF Ingestion** | **VERIFIED** | Extracts multi-page text, SHA-256 provenance, scanned-page OCR (`pytesseract`), bordered tables (`pdfplumber` + PyMuPDF `find_tables`), and source exercise counts across 5 real NCERT PDFs (`cemm101.pdf`, `ceev101.pdf`, `eemm101.pdf`, `fegp101.pdf`, `bejm109.pdf`). |
| **Interactive HTML5 & Bilingual LLE** | **VERIFIED** | Compiles offline-first Arena + Learning HTML5 (`<= 20 MiB`, `0` external URLs) with dark editorial UI, 1,500-word offline Hindi/phonics drawer (`#wp`), sentence-by-sentence `अ` / `अ All` toggles, misconception-gated `.teach` modals, and AVR interactive widgets. |
| **`.kpack` v2 Bundles & Exercise Parity** | **VERIFIED** | `aasha_lean_5stage_compiler.mjs` emits `<= 15 MiB` `.kpack` v2 bundles with `PENDING_REVIEW` lock, INT8 `sqlite-vec` index, source-grounded prompts, rotating `correct_index`, and exact `source_exercise_count <= contract_exercise_count` parity. |
| **Teacher → Student → Impact Proof** | **VERIFIED** | Proven end-to-end on **Class 6 Maths (`fegp101.pdf` — Patterns in Mathematics: 17 pages, 46/46 exercises)** and **Class 3 EVS (`ceev101.pdf` — Our Families and Communities: 18 pages, 4/4 exercises, 3 chapters)**: unapproved promotion blocked (`HTTP 409`), Teacher HITL approval promotes to `DEPLOYED`, Student PWA renders & scores deterministically via TEAS (`M = 0.6*H + 0.4*R` = 100%), awards `+100` Aasha Coins per chapter (balance `200`), and blocks duplicate coins on replay (`0` extra coins). |
| **Fail-Closed Assessment & Security Gates** | **VERIFIED** | Empty question sets, exercise-count drops, out-of-range answer keys, missing misconception explanations, external URLs, and unapproved `release_status` tampering all fail closed. |
| **Full Ecosystem CI (`npm run verify`)** | **VERIFIED** | **23/23** verification suites passing (`65` PWA precache assets, Merkle root `e073fce1f0b08011...`, `99` test files clean). |
| **Cloud-First Colab & Kaggle Workers** | **READY** | Both `automation/colab/colab_v6_unified_automation.ipynb` and `automation/kaggle/kaggle_v6_unified_automation.ipynb` boot standalone online from GitHub/Drive without needing the local PC online, run GPU Ollama (`qwen2.5:3b-instruct`), compile PDFs, run full online tests (`online_ci_receipt.json`), and emit `.delta.jsonl` receipts. |

---

## 2. What Is Still Pending (External Secrets & Cloud GPU Runs)

- **Live Kaggle GPU Run (Gate 5):** Blocked only because `KAGGLE_USERNAME` / `KAGGLE_KEY` are not stored inside this sandbox. Ready to execute on Kaggle via `automation/kaggle/kaggle_v6_unified_automation.ipynb` (`pavanshrivastav/aasha-aios-v6-gpu-factory`, linked to `pavanshrivastav/safe-learning`).
- **Live Colab GPU Run (Gate 6):** Ready to execute on Google Colab T4 GPU via `automation/colab/colab_v6_unified_automation.ipynb` using Colab Secrets (`KAGGLE_USERNAME`, `KAGGLE_KEY`, `N8N_API_KEY`, `N8N_WEBHOOK_URL`, `TELEGRAM_BOT_TOKEN`, `GH_PAT`).
- **GPU Bilingual Enrichment:** CPU fallback uses deterministic templates for Hindi stems/distractors; running Ollama (`qwen2.5:3b-instruct`) on Colab/Kaggle GPU upgrades those to full textbook-grounded bilingual explanations.

---

## 3. Clean Git Commit vs. Ignore Policy

- **Commit to Git (`aios/v2-bootstrap`):** Core Python/JS source code, unit & E2E tests, `.gitignore`, Colab/Kaggle notebooks, `kernel-metadata.json`, and plain-English master tracking docs (`AASHA_MASTER_STATUS.md`, `AASHA_MASTER_ROADMAP.md`).
- **Ignore / Never Commit:** Live SQLite databases (`aasha_operational.db`, `aasha_local.db`, `*.db-wal`, `*.db-shm`), runtime mirrors (`aasha_operational_mirror.json`), tarball caches (`aasha_codebase_cache_pack.tar.gz`), scratch build directories (`output/`, `g77_studio_jobs/`, `vendor_cache/hachi/`), `.bundle` files, and all private credentials/secrets.
