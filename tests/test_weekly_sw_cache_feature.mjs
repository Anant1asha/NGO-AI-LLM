import assert from "node:assert/strict";
import * as appMod from "../Aasha-AI/aasha-student-pwa/src/app.js";
import * as wscMod from "../Aasha-AI/aasha-student-pwa/src/features/weekly_sw_cache.js";

const expectedExports = [
  "buildWeeklySwManifestSummary",
  "renderWeeklySwManifestCard",
  "flushOfflineWeeklySwManifestQueue",
  "attachWeeklySwManifestHandlers",
  "buildStudentSwCacheSummary",
  "renderStudentSwCacheVerifierCard",
  "flushOfflineStudentSwCacheQueue",
  "attachStudentSwCacheHandlers",
  "buildCacheRepairDeltaSummary",
  "renderCacheRepairDeltaCard",
  "flushOfflineCacheRepairDeltaQueue",
  "attachCacheRepairDeltaHandlers",
  "buildCacheRepairConfirmSummary",
  "renderCacheRepairConfirmCard",
  "flushOfflineCacheRepairConfirmQueue",
  "attachCacheRepairConfirmHandlers",
  "buildWeeklySwE2ESummary",
  "renderWeeklySwE2EAuditCard",
  "flushOfflineWeeklySwE2EQueue",
  "attachWeeklySwE2EHandlers",
];

for (const sym of expectedExports) {
  assert.ok(sym in wscMod, `weekly_sw_cache.js missing export: ${sym}`);
  assert.equal(appMod[sym], wscMod[sym], `app.js re-export mismatch for ${sym}`);
}

assert.ok(wscMod.renderWeeklySwManifestCard({ centerId: "ctr-09", weekId: "2026-w50" }).includes("SWMF-CTR-09-2026-W50"));
assert.ok(wscMod.renderStudentSwCacheVerifierCard({ studentId: "stu-11" }).includes("STU-11"));
assert.ok(wscMod.renderCacheRepairDeltaCard({ centerId: "ctr-12" }).includes("CTR-12"));
assert.ok(wscMod.renderCacheRepairConfirmCard({ studentId: "stu-13" }).includes("STU-13"));
assert.ok(wscMod.renderWeeklySwE2EAuditCard({ centerId: "ctr-14" }).includes("CTR-14"));

function makeStorage(initial) {
  const store = new Map(Object.entries(initial));
  return {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
  };
}

let calls = 0;
const mockFetch = async () => {
  calls += 1;
  return { ok: calls % 2 === 1 };
};

const storage = makeStorage({
  aasha_weekly_sw_manifest_queue: JSON.stringify([
    { endpoint: "/api/teacher/weekly-sw-manifest", payload: { id: 1 } },
    { endpoint: "/api/teacher/weekly-sw-manifest", payload: { id: 2 } },
  ]),
  aasha_student_sw_cache_queue: JSON.stringify([
    { endpoint: "/api/student/sw-cache-verify", payload: { id: 1 } },
  ]),
});

assert.deepEqual(await wscMod.flushOfflineWeeklySwManifestQueue(mockFetch, storage, ""), { synced: 1, remaining: 1 });
assert.deepEqual(await wscMod.flushOfflineStudentSwCacheQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });

console.log(`✅ Weekly SW Cache Feature Module & Offline Flush Test PASSED (${expectedExports.length}/${expectedExports.length} exports verified).`);
