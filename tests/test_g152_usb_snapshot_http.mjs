import assert from "node:assert/strict";
import {
  attachUsbSnapshotHandlers,
  buildUsbSnapshotSummary,
  flushOfflineUsbSnapshotQueue,
  renderUsbSnapshotCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildUsbSnapshotSummary({
  centerId: "CTR-22",
  studentCount: 42,
});
assert.equal(summary.ok, true);

const cardHtml = renderUsbSnapshotCard(summary);
assert.ok(cardHtml.includes("<form id=\"usb-backup-snapshot-form\""));
assert.ok(cardHtml.includes("id=\"usb-backup-snapshot-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("usb-backup-snapshot-card"));

// 2. Live Fastify HTTP + negative 400/404 + G151->G152 snapshot + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty centerId or invalid studentCount
  const bad400 = await fetch(`${base}/api/center/usb-backup-snapshot`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", studentCount: -1 }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G151 WAL checkpoint
  const bad404 = await fetch(`${base}/api/center/usb-backup-snapshot`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-MISSING-99", studentCount: 42 }),
  });
  assert.equal(bad404.status, 404);

  // Seed G151 WAL checkpoint for CTR-22
  assert.equal((await fetch(`${base}/api/center/wal-recovery-checkpoint`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-22", replayedQueueItems: 2 }),
  })).status, 200);

  // Execute G152 USB/SD backup snapshot
  const r152 = await fetch(`${base}/api/center/usb-backup-snapshot`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-22", studentCount: 42 }),
  });
  assert.equal(r152.status, 200);
  const snap = await r152.json();
  assert.equal(snap.offlineOnly, true);
  assert.ok(snap.compressedBytes > 0);
  assert.ok(snap.snapshotGzipB64.length > 10);
  assert.equal(snap.snapshot_sha256.length, 64);

  // Fetch centre snapshots
  const getRes = await fetch(`${base}/api/center/CTR-22/usb-backup-snapshots`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.snapshots.length >= 1);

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
      if (id === "usb-backup-snapshot-form") {
        return {
          elements: {
            centerId: { value: "CTR-22" },
            studentCount: { value: "42" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "usb-backup-snapshot-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "usb-backup-snapshot-status") return statusEl;
      return null;
    },
  };

  attachUsbSnapshotHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_usb_snapshot_queue") || "[]").length, 1);

  const flushed = await flushOfflineUsbSnapshotQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_usb_snapshot_queue") || "[]").length, 0);

  console.log("G152_USB_SNAPSHOT_HTTP_PASS", snap.snapshot_sha256.slice(0, 12), listed.snapshots.length);
} finally {
  await app.close();
}
