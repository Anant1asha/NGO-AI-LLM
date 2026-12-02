import assert from "node:assert/strict";
import {
  attachResilienceE2ECertHandlers,
  buildResilienceE2ECertSummary,
  flushOfflineResilienceE2ECertQueue,
  renderResilienceE2ECertCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildResilienceE2ECertSummary({
  centerId: "CTR-G155",
  lastResilienceCertStatus: "READY_TO_CERTIFY",
});
assert.equal(summary.centerId, "CTR-G155");

const cardHtml = renderResilienceE2ECertCard(summary);
assert.ok(cardHtml.includes('<form id="resilience-e2e-cert-form"'));
assert.ok(cardHtml.includes('id="resilience-e2e-cert-sync-btn"'));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("resilience-e2e-cert-card"));

// 2. Live Fastify HTTP + negative 400/404 + G151->G152->G153->G154->G155 + DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400
  const bad400 = await fetch(`${base}/api/center/resilience-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G151-G154 chain
  const bad404 = await fetch(`${base}/api/center/resilience-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-MISSING-155" }),
  });
  assert.equal(bad404.status, 404);

  // Seed full G151 -> G152 -> G153 -> G154 chain
  assert.equal(
    (
      await fetch(`${base}/api/center/wal-recovery-checkpoint`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ centerId: "CTR-G155", replayedQueueItems: 5 }),
      })
    ).status,
    200
  );
  const snapRes = await fetch(`${base}/api/center/usb-backup-snapshot`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G155", studentCount: 44 }),
  });
  assert.equal(snapRes.status, 200);
  const snap = await snapRes.json();

  const replayRes = await fetch(`${base}/api/center/disaster-recovery-replay`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G155", snapshotId: snap.snapshotId }),
  });
  assert.equal(replayRes.status, 200);
  const replay = await replayRes.json();

  const mergeRes = await fetch(`${base}/api/center/peer-mesh-merge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G155",
      replayId: replay.replayId,
      peerDevices: [
        { deviceId: "TAB-01", lamportClock: 3, completedModules: 4, masteryScore: 81 },
        { deviceId: "TAB-02", lamportClock: 5, completedModules: 6, masteryScore: 88 },
      ],
    }),
  });
  assert.equal(mergeRes.status, 200);

  // Execute G155 E2E Certification
  const certRes = await fetch(`${base}/api/center/resilience-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G155" }),
  });
  assert.equal(certRes.status, 200);
  const cert = await certRes.json();
  assert.equal(cert.status, "ok");
  assert.equal(cert.certStatus, "RESILIENCE_CONTINUITY_CERTIFIED");
  assert.equal(cert.chainContinuityScore, 100);
  assert.equal(cert.mergedDeviceCount, 2);
  assert.equal(cert.cert_sha256.length, 64);

  const getRes = await fetch(`${base}/api/center/CTR-G155/resilience-e2e-certs`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.certs.length >= 1);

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
      if (id === "resilience-e2e-cert-form") {
        return {
          elements: { centerId: { value: "CTR-G155" } },
          addEventListener: (ev, fn) => {
            listeners[`form:${ev}`] = fn;
          },
        };
      }
      if (id === "resilience-e2e-cert-sync-btn") {
        return {
          addEventListener: (ev, fn) => {
            listeners[`sync:${ev}`] = fn;
          },
        };
      }
      if (id === "resilience-e2e-cert-status") return statusEl;
      return null;
    },
  };

  attachResilienceE2ECertHandlers(
    docStub,
    async () => {
      throw new Error("OFFLINE");
    },
    storage,
    base
  );
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_resilience_e2e_cert_queue_v1") || "[]").length, 1);

  const flushed = await flushOfflineResilienceE2ECertQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_resilience_e2e_cert_queue_v1") || "[]").length, 0);

  console.log("G155_RESILIENCE_E2E_HTTP_PASS", cert.cert_sha256.slice(0, 12), listed.certs.length);
} finally {
  await app.close();
}
