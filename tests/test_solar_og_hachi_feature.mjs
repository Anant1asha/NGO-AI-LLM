import assert from "node:assert/strict";
import * as appMod from "../Aasha-AI/aasha-student-pwa/src/app.js";
import * as soMod from "../Aasha-AI/aasha-student-pwa/src/features/solar_og_hachi.js";

const expectedExports = [
  "buildHachiSkillTreeSummary",
  "renderHachiSkillTreeCard",
  "flushOfflineHachiSkillTreeQueue",
  "attachHachiSkillTreeHandlers",
  "buildHachiMasteryTraceSummary",
  "renderHachiMasteryTraceCard",
  "flushOfflineHachiMasteryQueue",
  "attachHachiMasteryHandlers",
  "buildOgRemediationWorksheetSummary",
  "renderOgRemediationWorksheetCard",
  "flushOfflineOgWorksheetQueue",
  "attachOgWorksheetHandlers",
  "buildOgCurriculumE2ESummary",
  "renderOgCurriculumE2ECard",
  "flushOfflineOgE2EQueue",
  "attachOgE2EHandlers",
  "buildSolarOgDeltaSummary",
  "renderSolarOgDeltaCard",
  "flushOfflineSolarOgDeltaQueue",
  "attachSolarOgDeltaHandlers",
  "buildSolarOgDeltaReceiptSummary",
  "renderSolarOgDeltaReceiptCard",
  "flushOfflineSolarOgReceiveQueue",
  "attachSolarOgReceiveHandlers",
];

for (const sym of expectedExports) {
  assert.ok(sym in soMod, `solar_og_hachi.js missing export: ${sym}`);
  assert.equal(appMod[sym], soMod[sym], `app.js re-export mismatch for ${sym}`);
}

assert.ok(soMod.renderHachiSkillTreeCard({ graphId: "og-test-01" }).includes("OG-TEST-01"));
assert.ok(soMod.renderHachiMasteryTraceCard({ studentId: "stu-09" }).includes("STU-09"));
assert.ok(soMod.renderOgRemediationWorksheetCard({ centerId: "ctr-11" }).includes("CTR-11"));
assert.ok(soMod.renderOgCurriculumE2ECard({ centerId: "ctr-12" }).includes("CTR-12"));
assert.ok(soMod.renderSolarOgDeltaCard({ centerId: "ctr-13" }).includes("CTR-13"));
assert.ok(soMod.renderSolarOgDeltaReceiptCard({ receiverNodeId: "dist-14" }).includes("DIST-14"));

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
  aasha_hachi_og_queue: JSON.stringify([
    { endpoint: "/api/hachi/skill-tree", payload: { id: 1 } },
    { endpoint: "/api/hachi/skill-tree", payload: { id: 2 } },
  ]),
  aasha_hachi_mastery_queue: JSON.stringify([
    { endpoint: "/api/hachi/mastery-trace", payload: { id: 1 } },
  ]),
  aasha_og_worksheet_queue: JSON.stringify([
    { endpoint: "/api/og/remediation-worksheet", payload: { id: 1 } },
  ]),
  aasha_og_e2e_queue: JSON.stringify([
    { endpoint: "/api/og/curriculum-e2e-certify", payload: { id: 1 } },
  ]),
  aasha_solar_og_delta_queue: JSON.stringify([
    { endpoint: "/api/solar/og-delta-export", payload: { id: 1 } },
  ]),
  aasha_solar_og_receive_queue: JSON.stringify([
    { endpoint: "/api/solar/og-delta-receive", payload: { id: 1 } },
  ]),
});

assert.deepEqual(await soMod.flushOfflineHachiSkillTreeQueue(mockFetch, storage, ""), { synced: 1, remaining: 1 });
assert.deepEqual(await soMod.flushOfflineHachiMasteryQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });
assert.deepEqual(await soMod.flushOfflineOgWorksheetQueue(mockFetch, storage, ""), { synced: 0, remaining: 1 });
assert.deepEqual(await soMod.flushOfflineOgE2EQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });
assert.deepEqual(await soMod.flushOfflineSolarOgDeltaQueue(mockFetch, storage, ""), { synced: 0, remaining: 1 });
assert.deepEqual(await soMod.flushOfflineSolarOgReceiveQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });

console.log("✅ Solar OG & Hachi Skill Tree Feature Module & Offline Flush Test PASSED (24/24 exports verified).");
