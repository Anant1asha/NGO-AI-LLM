import assert from "node:assert/strict";
import {
  attachPeerMeshMergeHandlers,
  buildPeerMeshMergeSummary,
  flushOfflinePeerMeshMergeQueue,
  renderPeerMeshMergeCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildPeerMeshMergeSummary({
  centerId: "CTR-G154",
  replayId: "DRRPL-CTR-G154-SNAP",
  lastMergeStatus: "READY_TO_MERGE",
});
assert.equal(summary.centerId, "CTR-G154");

const cardHtml = renderPeerMeshMergeCard(summary);
assert.ok(cardHtml.includes('<form id="peer-mesh-merge-form"'));
assert.ok(cardHtml.includes('id="peer-mesh-merge-sync-btn"'));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("peer-mesh-merge-card"));

// 2. Live Fastify HTTP + negative 400/404 + G151->G152->G153->G154 + DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400
  const bad400 = await fetch(`${base}/api/center/peer-mesh-merge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", replayId: "", peerDevices: [] }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G153 replay receipt
  const bad404 = await fetch(`${base}/api/center/peer-mesh-merge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G154",
      replayId: "DRRPL-MISSING",
      peerDevices: [{ deviceId: "TAB-1", lamportClock: 1, completedModules: 2, masteryScore: 80 }],
    }),
  });
  assert.equal(bad404.status, 404);

  // Seed G151 -> G152 -> G153 -> G154
  assert.equal(
    (
      await fetch(`${base}/api/center/wal-recovery-checkpoint`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ centerId: "CTR-G154", replayedQueueItems: 4 }),
      })
    ).status,
    200
  );
  const snapRes = await fetch(`${base}/api/center/usb-backup-snapshot`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G154", studentCount: 40 }),
  });
  assert.equal(snapRes.status, 200);
  const snap = await snapRes.json();

  const replayRes = await fetch(`${base}/api/center/disaster-recovery-replay`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G154", snapshotId: snap.snapshotId }),
  });
  assert.equal(replayRes.status, 200);
  const replay = await replayRes.json();

  const mergeRes = await fetch(`${base}/api/center/peer-mesh-merge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G154",
      replayId: replay.replayId,
      peerDevices: [
        { deviceId: "TAB-01", lamportClock: 2, completedModules: 3, masteryScore: 70 },
        { deviceId: "TAB-01", lamportClock: 5, completedModules: 6, masteryScore: 85 },
        { deviceId: "TAB-02", lamportClock: 4, completedModules: 5, masteryScore: 79 },
      ],
    }),
  });
  assert.equal(mergeRes.status, 200);
  const merged = await mergeRes.json();
  assert.equal(merged.status, "ok");
  assert.equal(merged.mergedDeviceCount, 2);
  assert.equal(merged.conflictsResolved, 1);
  assert.equal(merged.maxLamportClock, 5);
  assert.equal(merged.merge_sha256.length, 64);

  const getRes = await fetch(`${base}/api/center/CTR-G154/peer-mesh-merges`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.merges.length >= 1);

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
      if (id === "peer-mesh-merge-form") {
        return {
          elements: {
            centerId: { value: "CTR-G154" },
            replayId: { value: replay.replayId },
            deviceId: { value: "TAB-03" },
            lamportClock: { value: "6" },
          },
          addEventListener: (ev, fn) => {
            listeners[`form:${ev}`] = fn;
          },
        };
      }
      if (id === "peer-mesh-merge-sync-btn") {
        return {
          addEventListener: (ev, fn) => {
            listeners[`sync:${ev}`] = fn;
          },
        };
      }
      if (id === "peer-mesh-merge-status") return statusEl;
      return null;
    },
  };

  attachPeerMeshMergeHandlers(
    docStub,
    async () => {
      throw new Error("OFFLINE");
    },
    storage,
    base
  );
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_peer_mesh_merge_queue_v1") || "[]").length, 1);

  const flushed = await flushOfflinePeerMeshMergeQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_peer_mesh_merge_queue_v1") || "[]").length, 0);

  console.log("G154_PEER_MESH_HTTP_PASS", merged.merge_sha256.slice(0, 12), listed.merges.length);
} finally {
  await app.close();
}
