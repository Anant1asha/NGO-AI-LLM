import assert from "node:assert/strict";
import * as appMod from "../Aasha-AI/aasha-student-pwa/src/app.js";
import * as adMod from "../Aasha-AI/aasha-student-pwa/src/features/attendance_dignity.js";

const expectedExports = [
  "buildAttendanceCheckinSummary",
  "renderAttendanceQrCheckinCard",
  "flushOfflineAttendanceCheckinQueue",
  "attachAttendanceCheckinHandlers",
  "buildAttendanceStreakSummary",
  "renderAttendanceStreakSevaCard",
  "flushOfflineAttendanceStreakQueue",
  "attachAttendanceStreakHandlers",
  "buildParentAttendanceDigestSummary",
  "renderParentAttendanceDigestCard",
  "flushOfflineParentAttendanceQueue",
  "attachParentAttendanceHandlers",
  "buildAttendanceE2ECertSummary",
  "renderAttendanceE2ECertCard",
  "flushOfflineAttendanceE2EQueue",
  "attachAttendanceE2EHandlers",
  "buildCentreAttendanceExportSummary",
  "renderCentreAttendanceExportCard",
  "flushOfflineCentreExportQueue",
  "attachCentreExportHandlers",
  "buildDignityBoardBriefSummary",
  "renderDignityBoardBriefCard",
  "flushOfflineDignityBriefQueue",
  "attachDignityBriefHandlers",
  "buildDistrictDignityRollupSummary",
  "renderDistrictDignityRollupCard",
  "flushOfflineDistrictRollupQueue",
  "attachDistrictRollupHandlers",
  "buildAttendanceToBoardCertSummary",
  "renderAttendanceToBoardCertCard",
  "flushOfflineFullChainCertQueue",
  "attachFullChainCertHandlers",
];

for (const sym of expectedExports) {
  assert.ok(sym in adMod, `attendance_dignity.js missing export: ${sym}`);
  assert.equal(appMod[sym], adMod[sym], `app.js re-export mismatch for ${sym}`);
}

assert.ok(adMod.renderAttendanceQrCheckinCard({ centerId: "ctr-03" }).includes("CTR-03"));
assert.ok(adMod.renderAttendanceStreakSevaCard({ studentId: "stu-04" }).includes("STU-04"));
assert.ok(adMod.renderParentAttendanceDigestCard({ studentId: "stu-05" }).includes("STU-05"));
assert.ok(adMod.renderAttendanceE2ECertCard({ centerId: "ctr-06" }).includes("CTR-06"));
assert.ok(adMod.renderCentreAttendanceExportCard({ centerId: "ctr-07" }).includes("CTR-07"));
assert.ok(adMod.renderDignityBoardBriefCard({ centerId: "ctr-08" }).includes("CTR-08"));
assert.ok(adMod.renderDistrictDignityRollupCard({ districtId: "dist-02" }).includes("DIST-02"));
assert.ok(adMod.renderAttendanceToBoardCertCard({ districtId: "dist-03" }).includes("DIST-03"));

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
  aasha_attendance_qr_queue: JSON.stringify([
    { endpoint: "/api/attendance/qr-checkin", payload: { id: 1 } },
    { endpoint: "/api/attendance/qr-checkin", payload: { id: 2 } },
  ]),
  aasha_attendance_streak_queue: JSON.stringify([
    { endpoint: "/api/attendance/streak-seva", payload: { id: 1 } },
  ]),
});

assert.deepEqual(await adMod.flushOfflineAttendanceCheckinQueue(mockFetch, storage, ""), { synced: 1, remaining: 1 });
assert.deepEqual(await adMod.flushOfflineAttendanceStreakQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });

console.log(`✅ Attendance & Dignity Feature Module & Offline Flush Test PASSED (${expectedExports.length}/${expectedExports.length} exports verified).`);
