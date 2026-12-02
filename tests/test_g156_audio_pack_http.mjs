import assert from "node:assert/strict";
import {
  attachAudioPackVerifyHandlers,
  buildAudioPackVerifySummary,
  flushOfflineAudioPackQueue,
  renderAudioPackVerifyCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildAudioPackVerifySummary({
  centerId: "CTR-G156",
  lastAudioPackStatus: "READY_TO_VERIFY",
});
assert.equal(summary.centerId, "CTR-G156");

const cardHtml = renderAudioPackVerifyCard(summary);
assert.ok(cardHtml.includes('<form id="audio-pack-verify-form"'));
assert.ok(cardHtml.includes('id="audio-pack-verify-sync-btn"'));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("audio-pack-verify-card"));

// 2. Live Fastify HTTP + negative 400/404 + G151..G156 chain + DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400
  const bad400 = await fetch(`${base}/api/center/audio-pack-verify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", audioTracks: [] }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G155 resilience cert
  const bad404 = await fetch(`${base}/api/center/audio-pack-verify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-MISSING-156",
      audioTracks: [{ trackId: "T1", locale: "hi-IN", byteSize: 4096, trackSha256: "a".repeat(64) }],
    }),
  });
  assert.equal(bad404.status, 404);

  // Seed G151 -> G152 -> G153 -> G154 -> G155
  assert.equal(
    (
      await fetch(`${base}/api/center/wal-recovery-checkpoint`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ centerId: "CTR-G156", replayedQueueItems: 2 }),
      })
    ).status,
    200
  );
  const snap = await (
    await fetch(`${base}/api/center/usb-backup-snapshot`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ centerId: "CTR-G156", studentCount: 30 }),
    })
  ).json();
  const replay = await (
    await fetch(`${base}/api/center/disaster-recovery-replay`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ centerId: "CTR-G156", snapshotId: snap.snapshotId }),
    })
  ).json();
  assert.equal(
    (
      await fetch(`${base}/api/center/peer-mesh-merge`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          centerId: "CTR-G156",
          replayId: replay.replayId,
          peerDevices: [{ deviceId: "TAB-01", lamportClock: 2, completedModules: 3, masteryScore: 84 }],
        }),
      })
    ).status,
    200
  );
  assert.equal(
    (
      await fetch(`${base}/api/center/resilience-e2e-certify`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ centerId: "CTR-G156" }),
      })
    ).status,
    200
  );

  // Execute G156 Audio Pack Verify
  const packRes = await fetch(`${base}/api/center/audio-pack-verify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G156",
      audioTracks: [
        { trackId: "FRAC-HI-01", locale: "hi-IN", byteSize: 81920, trackSha256: "a".repeat(64) },
        { trackId: "FRAC-EN-01", locale: "en-IN", byteSize: 75000, trackSha256: "b".repeat(64) },
      ],
    }),
  });
  assert.equal(packRes.status, 200);
  const pack = await packRes.json();
  assert.equal(pack.status, "ok");
  assert.equal(pack.packStatus, "AUDIO_PACK_VERIFIED");
  assert.equal(pack.trackCount, 2);
  assert.equal(pack.totalBytes, 156920);
  assert.equal(pack.pack_sha256.length, 64);

  const getRes = await fetch(`${base}/api/center/CTR-G156/audio-packs`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.packs.length >= 1);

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
      if (id === "audio-pack-verify-form") {
        return {
          elements: {
            centerId: { value: "CTR-G156" },
            locale: { value: "hi-IN" },
          },
          addEventListener: (ev, fn) => {
            listeners[`form:${ev}`] = fn;
          },
        };
      }
      if (id === "audio-pack-verify-sync-btn") {
        return {
          addEventListener: (ev, fn) => {
            listeners[`sync:${ev}`] = fn;
          },
        };
      }
      if (id === "audio-pack-verify-status") return statusEl;
      return null;
    },
  };

  attachAudioPackVerifyHandlers(
    docStub,
    async () => {
      throw new Error("OFFLINE");
    },
    storage,
    base
  );
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_audio_pack_verify_queue_v1") || "[]").length, 1);

  const flushed = await flushOfflineAudioPackQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_audio_pack_verify_queue_v1") || "[]").length, 0);

  console.log("G156_AUDIO_PACK_HTTP_PASS", pack.pack_sha256.slice(0, 12), listed.packs.length);
} finally {
  await app.close();
}
