# Active Chunk Context
- **Updated**: 2026-12-04T03:32:34Z
- **Branch**: `aios/v2-bootstrap`
- **HITL Review Workflow**: `hitl_chapter_reviews` SQLite table + `POST /api/hitl-arena/:chapterId/review` + `GET /api/hitl-arena/reviews` + `GET /api/k12-curriculum` `hitlStatus` enrichment + PWA `k12-hitl-status-badge` & `buildHitlReviewPayload`.
- **PWA SW Precache**: `sw.js` & `sw_cache_manifest.json` Merkle `b7ffe1e9185e5c07ebd2d3e6d5100286d07ffe790f32ebd118ec0b4c39e0ab6d` (54 assets, includes `/api/hitl-arena/reviews`).
