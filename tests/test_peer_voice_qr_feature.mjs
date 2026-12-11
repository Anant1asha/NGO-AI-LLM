import assert from "node:assert/strict";
import * as appMod from "../Aasha-AI/aasha-student-pwa/src/app.js";
import * as pvqMod from "../Aasha-AI/aasha-student-pwa/src/features/peer_voice_qr.js";

const expectedExports = [
  "buildPeerVoiceChallengeSummary",
  "renderPeerVoiceChallengeCard",
  "flushOfflinePeerVoiceQueue",
  "attachPeerVoiceHandlers",
  "buildVoiceLeaderboardSummary",
  "renderVoiceEloLeaderboardCard",
  "flushOfflineVoiceLeaderboardQueue",
  "attachVoiceLeaderboardHandlers",
  "buildParentVoiceQrSummary",
  "renderParentVoiceQrBadgeCard",
  "flushOfflineParentVoiceQrQueue",
  "attachParentVoiceQrHandlers",
  "parseParentVoiceQrPayload",
  "renderParentQrVerifierCard",
  "flushOfflineParentQrVerifierQueue",
  "attachParentQrVerifierHandlers",
  "buildPeerVoiceE2ESummary",
  "renderPeerVoiceE2EAuditCard",
  "flushOfflinePeerVoiceE2EQueue",
  "attachPeerVoiceE2EHandlers",
];

for (const sym of expectedExports) {
  assert.ok(sym in pvqMod, `peer_voice_qr.js missing export: ${sym}`);
  assert.equal(appMod[sym], pvqMod[sym], `app.js re-export mismatch for ${sym}`);
}

assert.ok(pvqMod.renderPeerVoiceChallengeCard({ challengerId: "stu-a", defenderId: "stu-b" }).includes("STU-A"));
assert.ok(pvqMod.renderVoiceEloLeaderboardCard({ centerId: "ctr-21" }).includes("CTR-21"));
assert.ok(pvqMod.renderParentVoiceQrBadgeCard({ studentId: "stu-22" }).includes("STU-22"));
assert.ok(pvqMod.renderParentQrVerifierCard({ qrPayload: "AASHA-VQR|VQR-CTR-23-2026-W50-STU-23|STU-23|CTR-23|1350|abcdef123456" }).includes("STU-23 (Elo 1350)"));
assert.ok(pvqMod.renderPeerVoiceE2EAuditCard({ centerId: "ctr-24" }).includes("CTR-24"));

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
  aasha_peer_voice_queue: JSON.stringify([
    { endpoint: "/api/student/peer-voice-challenge", payload: { id: 1 } },
    { endpoint: "/api/student/peer-voice-challenge", payload: { id: 2 } },
  ]),
  aasha_voice_leaderboard_queue: JSON.stringify([
    { endpoint: "/api/student/voice-leaderboard", payload: { id: 1 } },
  ]),
});

assert.deepEqual(await pvqMod.flushOfflinePeerVoiceQueue(mockFetch, storage, ""), { synced: 1, remaining: 1 });
assert.deepEqual(await pvqMod.flushOfflineVoiceLeaderboardQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });

console.log(`✅ Peer Voice & Parent QR Feature Module & Offline Flush Test PASSED (${expectedExports.length}/${expectedExports.length} exports verified).`);
