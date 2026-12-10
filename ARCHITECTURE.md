# Architecture & Offline-First Sync Contracts

## 1. Core Subsystems

1. **Student & Facilitator PWA (`Aasha-AI/aasha-student-pwa/`)**
   - `sw.js`: Precaches `40` API/app routes and `55` static/bundle assets verified against `src/sw_cache_manifest.json` (`merkle_root_sha256`).
   - `src/app.js` & `src/features/`: Renders Student Home, Learn, Practice, Rewards, Store, and Facilitator Cohort Dashboard views. Uses `localStorage` outboxes and cached fallbacks (`aasha_seva_cert_<id>`) when offline.
2. **Centre Server (`Aasha-AI/server/server.js`)**
   - Fastify + `better-sqlite3` local centre server.
   - Serves K-12 curriculum, HITL review queues, TEAS telemetry ingestion/export, Studio PDF-to-HTML5 compile jobs, batch benchmarks, LAN QR pack shares, and signed Student Seva Certificates (`GET /api/student/:id/seva-certificate`).
3. **Universal Book-to-HTML5 Compiler (`src/aasha/orchestrator/g77_book_to_html5_compiler.py`)**
   - Compiles uploaded PDF/TXT school textbooks into separate per-chapter offline HTML5 files (`<= 20 MiB` each, `0` external URLs) plus `book_index.json` (`indexSha256`).
   - Extracts embedded PDF figures as base64 data URIs and falls back to `pdftoppm` + `tesseract` OCR for scanned PDFs.
4. **Teacher & Facilitator CoPilot (`src/aasha/orchestrator/phase_g4_knowledge_graph_and_teacher_copilot.py`)**
   - Generates `Teacher_Facilitator_CoPilot_v5.html`, a single-file offline dashboard (`0` external URLs) with batch benchmark CSV/JSON export, Seva certificate lookup, offline `localStorage` fallback, bilingual Parent SMS copy, and printable Seva card HTML export.

## 2. Key REST Contracts

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/api/k12-curriculum` | `GET` | List certified K-12 & FLN chapters |
| `/api/hitl-arena/reviews` | `GET` / `POST` | Teacher HITL review queue and batch sync replay |
| `/api/studio/pdf-compile-job` | `POST` | Create/execute PDF-to-HTML5 compilation jobs |
| `/api/studio/pdf-compile-job/:jobId/index` | `GET` | Per-chapter byte sizes, `<= 20 MiB` and `0`-URL audit |
| `/api/studio/batch-benchmarks` | `GET` / `POST` | Record and inspect batch compiler benchmarks |
| `/api/student/:id/seva-certificate` | `GET` | Signed Seva certificate + bilingual `parent_sms_en`/`hi` |
