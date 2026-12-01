import assert from "node:assert/strict";
import {
  attachWalRecoveryHandlers,
  buildWalRecoverySummary,
  flushOfflineWalRecoveryQueue,
  renderWalRecoveryCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildWalRecoverySummary({
  centerId: "CTR-21",
  replayedQueueItems: 4,
});
assert.equal(summary.ok, true);

const cardHtml = renderWalRecoveryCard(summary);
assert.ok(cardHtml.includes("<form id=\"wal-recovery-checkpoint-form\""));
assert.ok(cardHtml.includes("id=\"wal-recovery-checkpoint-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("wal-recovery-checkpoint-card"));

// 2. Live Fastify HTTP + negative 400 + live SQLite WAL checkpoint + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty centerId or negative replayedQueueItems
  const bad400 = await fetch(`${base}/api/center/wal-recovery-checkpoint`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", replayedQueueItems: -1 }),
  });
  assert.equal(bad400.status, 400);

  // Valid WAL recovery checkpoint
  const r151 = await fetch(`${base}/api/center/wal-recovery-checkpoint`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-21", replayedQueueItems: 4 }),
  });
  assert.equal(r151.status, 200);
  const chk = await r151.json();
  assert.equal(chk.offlineOnly, true);
  assert.equal(chk.walModeVerified, true);
  assert.equal(chk.recoveryStatus, "WAL_RECOVERY_CLEAN");
  assert.equal(chk.recovery_checkpoint_sha256.length, 64);

  // Fetch centre WAL checkpoints
  const getRes = await fetch(`${base}/api/center/CTR-21/wal-recovery-checkpoints`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.checkpoints.length >= 1);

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
      if (id === "wal-recovery-checkpoint-form") {
        return {
          elements: {
            centerId: { value: "CTR-21" },
            replayedQueueItems: { value: "4" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "wal-recovery-checkpoint-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "wal-recovery-checkpoint-status") return statusEl;
      return null;
    },
  };

  attachWalRecoveryHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_wal_recovery_queue") || "[]").length, 1);

  const flushed = await flushOfflineWalRecoveryQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_wal_recovery_queue") || "[]").length, 0);

  console.log("G151_WAL_RECOVERY_HTTP_PASS", chk.recovery_checkpoint_sha256.slice(0, 12), listed.checkpoints.length);
} finally {
  await app.close();
}
