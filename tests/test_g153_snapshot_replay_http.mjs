import assert from "node:assert/strict";
import {
  attachDisasterRecoveryReplayHandlers,
  buildDisasterRecoveryReplaySummary,
  flushOfflineDisasterRecoveryReplayQueue,
  renderDisasterRecoveryReplayCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildDisasterRecoveryReplaySummary({
  centerId: "CTR-G153",
  snapshotId: "USBSNP-CTR-G153-100B",
  lastReplayStatus: "READY_FOR_REPLAY",
});
assert.equal(summary.centerId, "CTR-G153");

const cardHtml = renderDisasterRecoveryReplayCard(summary);
assert.ok(cardHtml.includes('<form id="dr-snapshot-replay-form"'));
assert.ok(cardHtml.includes('id="dr-snapshot-replay-sync-btn"'));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("dr-snapshot-replay-card"));

// 2. Live Fastify HTTP + negative 400/404 + G151->G152->G153 replay + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty centerId or snapshotId
  const bad400 = await fetch(`${base}/api/center/disaster-recovery-replay`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", snapshotId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G152 snapshot
  const bad404 = await fetch(`${base}/api/center/disaster-recovery-replay`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G153", snapshotId: "USBSNP-MISSING-0B" }),
  });
  assert.equal(bad404.status, 404);

  // Seed G151 WAL checkpoint -> G152 USB snapshot -> G153 Disaster-Recovery Replay
  assert.equal(
    (
      await fetch(`${base}/api/center/wal-recovery-checkpoint`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ centerId: "CTR-G153", replayedQueueItems: 3 }),
      })
    ).status,
    200
  );

  const r152 = await fetch(`${base}/api/center/usb-backup-snapshot`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G153", studentCount: 36 }),
  });
  assert.equal(r152.status, 200);
  const snap = await r152.json();

  const r153 = await fetch(`${base}/api/center/disaster-recovery-replay`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G153", snapshotId: snap.snapshotId }),
  });
  assert.equal(r153.status, 200);
  const replay = await r153.json();
  assert.equal(replay.status, "ok");
  assert.equal(replay.replayStatus, "RESTORED_AND_VERIFIED");
  assert.equal(replay.replayedKeysCount, 4);
  assert.equal(replay.replay_sha256.length, 64);

  // Fetch centre replays
  const getRes = await fetch(`${base}/api/center/CTR-G153/disaster-recovery-replays`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.replays.length >= 1);
  assert.equal(listed.replays[0].snapshotId, snap.snapshotId);

  // Interactive DOM offline queue fallback & flush
  const memStore = new Map();
  const storage = {
    getItem: (k) => memStore.get(k) ?? null,
    setItem: (k, v) => memStore.set(k, String(v)),
  };
  const listeners = {};
  const statusEl = { textContent: "" };
  const docStub = {
    getElementById: (id) => {
      if (id === "dr-snapshot-replay-form") {
        return {
          elements: {
            centerId: { value: "CTR-G153" },
            snapshotId: { value: snap.snapshotId },
          },
          addEventListener: (ev, fn) => {
            listeners[`form:${ev}`] = fn;
          },
        };
      }
      if (id === "dr-snapshot-replay-sync-btn") {
        return {
          addEventListener: (ev, fn) => {
            listeners[`sync:${ev}`] = fn;
          },
        };
      }
      if (id === "dr-snapshot-replay-status") return statusEl;
      return null;
    },
  };

  attachDisasterRecoveryReplayHandlers(
    docStub,
    async () => {
      throw new Error("OFFLINE");
    },
    storage,
    base
  );
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_dr_replay_queue_v1") || "[]").length, 1);

  const flushed = await flushOfflineDisasterRecoveryReplayQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_dr_replay_queue_v1") || "[]").length, 0);

  console.log("G153_SNAPSHOT_REPLAY_HTTP_PASS", replay.replay_sha256.slice(0, 12), listed.replays.length);
} finally {
  await app.close();
}
