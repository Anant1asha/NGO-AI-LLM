# Active Chunk Context
- **Updated**: 2026-12-04T11:09:43Z
- **Branch**: `aios/v2-bootstrap`
- **Offline HITL Outbox & Batch Sync**: `sync.js` (`enqueueHitlReview`, `syncPendingHitlReviewsWithServer`) + `app.js` (`wireHitlReviewQueueHandlers` `syncState` fallback) + `server.js` (`POST /api/hitl-arena/reviews/batch`).
- **PWA SW Precache**: `sw.js` & `sw_cache_manifest.json` Merkle `6cae0fc84da7f0573816d6c79168161767618c59b734b18a74503e692e1fcd1c` (54 assets).
