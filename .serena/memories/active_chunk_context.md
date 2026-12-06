# Active Chunk Context
- **Updated**: 2026-12-06T07:04:55Z
- **Branch**: `aios/v2-bootstrap`
- **K-12 TEAS Telemetry Bridge**: `k12_teas_telemetry` SQLite + `POST /api/k12-curriculum/:chapterId/teas-telemetry` + `GET /api/k12-curriculum/stats` `teas_telemetry` (`server.js`) + `enqueueK12TeasTelemetry` / `syncK12TeasTelemetryWithServer` (`sync.js`).
- **PWA SW Precache & CI**: `sw.js` & `sw_cache_manifest.json` Merkle `6d1b4fa5ed5b937092e242e2344032dfecff1e503a1768727b654f9b6aad338a` (54 assets, 31 SW routes); 28/28 K-12 bundles.
