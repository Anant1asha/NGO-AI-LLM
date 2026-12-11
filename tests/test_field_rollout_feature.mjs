import assert from "node:assert/strict";
import * as appMod from "../Aasha-AI/aasha-student-pwa/src/app.js";
import * as frMod from "../Aasha-AI/aasha-student-pwa/src/features/field_rollout.js";

const expectedExports = [
  "buildFieldSignoffSummary",
  "renderFieldSignoffCard",
  "flushOfflineFieldSignoffQueue",
  "attachFieldSignoffHandlers",
  "buildFieldRolloutSummary",
  "renderFieldRolloutCard",
  "flushOfflineFieldRolloutQueue",
  "attachFieldRolloutHandlers",
  "buildWalRecoverySummary",
  "renderWalRecoveryCard",
  "flushOfflineWalRecoveryQueue",
  "attachWalRecoveryHandlers",
  "buildUsbSnapshotSummary",
  "renderUsbSnapshotCard",
  "flushOfflineUsbSnapshotQueue",
  "attachUsbSnapshotHandlers",
];

for (const sym of expectedExports) {
  assert.ok(sym in frMod, `field_rollout.js missing export: ${sym}`);
  assert.equal(appMod[sym], frMod[sym], `app.js re-export mismatch for ${sym}`);
}

assert.ok(frMod.renderFieldSignoffCard({ centerId: "ctr-99" }).includes("CTR-99"));
assert.ok(frMod.renderFieldRolloutCard({ districtId: "dist-01" }).includes("DIST-01"));
assert.ok(frMod.renderWalRecoveryCard({ centerId: "ctr-wal" }).includes("CTR-WAL"));
assert.ok(frMod.renderUsbSnapshotCard({ centerId: "ctr-usb" }).includes("CTR-USB"));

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
  aasha_field_signoff_queue: JSON.stringify([
    { endpoint: "/api/center/field-deployment-signoff", payload: { id: 1 } },
    { endpoint: "/api/center/field-deployment-signoff", payload: { id: 2 } },
  ]),
  aasha_field_rollout_queue: JSON.stringify([
    { endpoint: "/api/district/field-rollout-certify", payload: { id: 1 } },
  ]),
  aasha_wal_recovery_queue: JSON.stringify([
    { endpoint: "/api/center/wal-recovery-checkpoint", payload: { id: 1 } },
  ]),
  aasha_usb_snapshot_queue: JSON.stringify([
    { endpoint: "/api/center/usb-backup-snapshot", payload: { id: 1 } },
  ]),
});

assert.deepEqual(await frMod.flushOfflineFieldSignoffQueue(mockFetch, storage, ""), { synced: 1, remaining: 1 });
assert.deepEqual(await frMod.flushOfflineFieldRolloutQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });
assert.deepEqual(await frMod.flushOfflineWalRecoveryQueue(mockFetch, storage, ""), { synced: 0, remaining: 1 });
assert.deepEqual(await frMod.flushOfflineUsbSnapshotQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });

console.log("✅ Field Rollout Feature Module & Offline Flush Test PASSED (16/16 exports verified).");
