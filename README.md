# AASHA Learning Ecosystem

Offline-first K-12 & vocational learning platform built for rural and low-connectivity learning centres across India.

- **28 NCERT/FLN Chapters** across Grades 1–12 (`9` Foundational Literacy & Numeracy)
- **40 Offline Service Worker Routes** with Merkle-verified asset precaching (`<= 20 MiB` per child module, `0` external URLs)
- **Universal Book-to-HTML5 Compiler** turning PDF/TXT textbooks into interactive offline chapters with OCR & embedded figures
- **Teacher & Facilitator CoPilot** (`Teacher_Facilitator_CoPilot_v5.html`) with cohort analytics, Seva certificates, and bilingual Parent SMS

---

## Architecture at a Glance

```
+-----------------------------+        LAN / Offline Sync        +------------------------------+
|   Student & Facilitator     | <------------------------------> |   Centre Fastify + SQLite    |
|   PWA (Aasha-AI/aasha-      |   HITL reviews, TEAS telemetry,  |   Server (Aasha-AI/server/)  |
|   student-pwa/)             |   Seva certificates, LAN packs   |   better-sqlite3 + REST APIs |
+-----------------------------+                                  +------------------------------+
               ^                                                                ^
               | 0-URL <=20MiB HTML5 bundles                                    |
               |                                                                |
+-----------------------------+                                  +------------------------------+
|  Book-to-HTML5 Compiler     |                                  |  Teacher CoPilot (Offline)   |
|  src/aasha/orchestrator/    |                                  |  Teacher_Facilitator_        |
|  g77_book_to_html5_         |                                  |  CoPilot_v5.html (0 URLs)    |
|  compiler.py                |                                  |  JSON / CSV / Printable Card |
+-----------------------------+                                  +------------------------------+
```

See [ARCHITECTURE.md](./ARCHITECTURE.md) for the complete system design, SQLite schema, and offline sync contracts.

---

## 60-Second Quickstart

### Prerequisites
- **Node.js** `>= 18` (recommended `20+`)
- **Python** `>= 3.11`
- Optional for scanned PDF OCR: `pdftoppm` (`poppler-utils`) and `tesseract`

### 1. Install & Build Native SQLite Binding
```bash
cd Aasha-AI/server
npm install
npm rebuild better-sqlite3
cd ../..
```

### 2. Run the Full Verification Suite
```bash
npm run verify
```
This runs the full HTTP integration suites (K-12 Curriculum, Studio Book Compiler, HITL Review & Sync Replay), Service Worker Merkle precache check, K-12 ecosystem audit, Python Teacher CoPilot unit tests, and the 28-point HTML5 QA gate.

### 3. Start the Local Centre Server
```bash
npm run dev:api
```

---

## Repository Structure

| Path | Purpose |
| :--- | :--- |
| `Aasha-AI/aasha-student-pwa/` | Offline-first Student & Facilitator PWA (`sw.js`, `src/app.js`, `src/features/`) |
| `Aasha-AI/server/` | Local Centre Fastify HTTP + SQLite API server (`server.js`, `db.js`) |
| `Aasha-AI/aasha-pipeline-with-master-json/` | Chapter assembly pipeline, `qa/run_qa.js`, and generated offline HTML5 packs |
| `src/aasha/orchestrator/` | Python Book-to-HTML5 compiler, Teacher CoPilot generator, and orchestration modules |
| `tests/` | Python `unittest` suites and Node HTTP/SW end-to-end integration tests |
| `scripts/` | Ecosystem audit, secret scanning, unified verification, and bundle builders |
| `docs/archive/` | Historical engineering state snapshots |
| `CHANGELOG.md` & `VERIFICATION_REPORT.md` | Release history and verified test matrices |

---

## Engineering Standards

- **Zero External URLs**: Every generated offline learning HTML5 file and Teacher CoPilot HTML file must have `0` external `http://` or `https://` requests.
- **20 MiB Bundle Cap**: Every child chapter HTML5 bundle must stay `<= 20 MiB` (`20,971,520` bytes) for low-RAM Android devices and SD-card/LAN distribution.
- **Security Gate**: Staged commits are scanned via `node scripts/lint_staged_secrets.mjs --staged`.

See [CONTRIBUTING.md](./CONTRIBUTING.md) for branch conventions and PR checklist.
