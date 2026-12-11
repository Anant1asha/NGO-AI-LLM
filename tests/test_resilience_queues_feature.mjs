import assert from "node:assert/strict";
import * as appMod from "../Aasha-AI/aasha-student-pwa/src/app.js";
import * as rqMod from "../Aasha-AI/aasha-student-pwa/src/features/resilience_queues.js";

const expectedExports = [
  "DR_REPLAY_QUEUE_KEY",
  "buildDisasterRecoveryReplaySummary",
  "renderDisasterRecoveryReplayCard",
  "flushOfflineDisasterRecoveryReplayQueue",
  "attachDisasterRecoveryReplayHandlers",
  "PEER_MESH_QUEUE_KEY",
  "buildPeerMeshMergeSummary",
  "renderPeerMeshMergeCard",
  "flushOfflinePeerMeshMergeQueue",
  "attachPeerMeshMergeHandlers",
  "RESILIENCE_CERT_QUEUE_KEY",
  "buildResilienceE2ECertSummary",
  "renderResilienceE2ECertCard",
  "flushOfflineResilienceE2ECertQueue",
  "attachResilienceE2ECertHandlers",
  "AUDIO_PACK_QUEUE_KEY",
  "buildAudioPackVerifySummary",
  "renderAudioPackVerifyCard",
  "flushOfflineAudioPackQueue",
  "attachAudioPackVerifyHandlers",
];

for (const sym of expectedExports) {
  assert.ok(sym in rqMod, `resilience_queues.js missing export: ${sym}`);
  assert.equal(appMod[sym], rqMod[sym], `app.js re-export mismatch for ${sym}`);
}

// Render checks
assert.ok(rqMod.renderDisasterRecoveryReplayCard({ centerId: "ctr-up-01" }).includes("CTR-UP-01"));
assert.ok(rqMod.renderPeerMeshMergeCard({ replayId: "RPL-99" }).includes("RPL-99"));
assert.ok(rqMod.renderResilienceE2ECertCard({ lastResilienceCertStatus: "CERTIFIED" }).includes("CERTIFIED"));
assert.ok(rqMod.renderAudioPackVerifyCard({ lastAudioPackStatus: "VERIFIED" }).includes("VERIFIED"));

// Offline queue flush checks (1 success + 1 failure retained)
function makeStorage(initial) {
  const store = new Map(Object.entries(initial));
  return {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
  };
}

let callCount = 0;
const mockFetch = async () => {
  callCount += 1;
  return { ok: callCount % 2 === 1 };
};

const storage = makeStorage({
  [rqMod.DR_REPLAY_QUEUE_KEY]: JSON.stringify([{ payload: { id: 1 } }, { payload: { id: 2 } }]),
  [rqMod.PEER_MESH_QUEUE_KEY]: JSON.stringify([{ payload: { id: 1 } }]),
  [rqMod.RESILIENCE_CERT_QUEUE_KEY]: JSON.stringify([{ payload: { id: 1 } }]),
  [rqMod.AUDIO_PACK_QUEUE_KEY]: JSON.stringify([{ payload: { id: 1 } }]),
});

const drOut = await rqMod.flushOfflineDisasterRecoveryReplayQueue(mockFetch, storage, "");
assert.deepEqual(drOut, { synced: 1, remaining: 1 });

const pmOut = await rqMod.flushOfflinePeerMeshMergeQueue(mockFetch, storage, "");
assert.deepEqual(pmOut, { synced: 1, remaining: 0 });

const rcOut = await rqMod.flushOfflineResilienceE2ECertQueue(mockFetch, storage, "");
assert.deepEqual(rcOut, { synced: 0, remaining: 1 });

const apOut = await rqMod.flushOfflineAudioPackQueue(mockFetch, storage, "");
assert.deepEqual(apOut, { synced: 1, remaining: 0 });

console.log("✅ Resilience Queues Feature Module & Offline Flush Test PASSED (20/20 exports verified).");
