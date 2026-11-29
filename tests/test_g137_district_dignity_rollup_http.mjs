import assert from "node:assert/strict";
import {
  attachDistrictRollupHandlers,
  buildDistrictDignityRollupSummary,
  flushOfflineDistrictRollupQueue,
  renderDistrictDignityRollupCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildDistrictDignityRollupSummary({ districtId: "DIST-GBN-01" });
assert.equal(summary.ok, true);

const cardHtml = renderDistrictDignityRollupCard(summary);
assert.ok(cardHtml.includes("<form id=\"district-dignity-rollup-form\""));
assert.ok(cardHtml.includes("id=\"district-dignity-rollup-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("district-dignity-rollup-card"));

// 2. Live Fastify HTTP + negative 400/404 + multi-centre G131->G136->G137 rollup + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty districtId
  const bad400 = await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: centerIds with zero G136 briefs
  const bad404 = await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-01", centerIds: ["CTR-NONE-99"] }),
  });
  assert.equal(bad404.status, 404);

  // Seed 2 centres (CTR-07A, CTR-07B) through G131 -> G136
  for (const [cid, sid, days, xp] of [
    ["CTR-07A", "STU-07A", 8, 120],
    ["CTR-07B", "STU-07B", 6, 90],
  ]) {
    assert.equal((await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ centerId: cid, studentId: sid, sessionDate: "2026-11-29", attendanceStatus: "PRESENT" }),
    })).status, 200);
    assert.equal((await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ centerId: cid, studentId: sid, streakDays: days }),
    })).status, 200);
    assert.equal((await fetch(`${base}/api/parent/attendance-streak-digest`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ studentId: sid, centerId: cid, streakDays: days, sevaXpAwarded: xp }),
    })).status, 200);
    assert.equal((await fetch(`${base}/api/center/attendance-e2e-certify`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ studentId: sid, centerId: cid, streakDays: days, sevaXpAwarded: xp }),
    })).status, 200);
    assert.equal((await fetch(`${base}/api/center/attendance-cohort-export`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ centerId: cid }),
    })).status, 200);
    assert.equal((await fetch(`${base}/api/center/dignity-board-brief`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ centerId: cid }),
    })).status, 200);
  }

  // Execute G137 district rollup across CTR-07A and CTR-07B
  const r137 = await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-01", centerIds: ["CTR-07A", "CTR-07B"] }),
  });
  assert.equal(r137.status, 200);
  const rollup = await r137.json();
  assert.equal(rollup.offlineOnly, true);
  assert.equal(rollup.centreCount, 2);
  assert.equal(rollup.equityParityScore, 0.75);
  assert.equal(rollup.rollup_sha256.length, 64);

  // Fetch district rollups
  const getRes = await fetch(`${base}/api/district/DIST-GBN-01/dignity-equity-rollups`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.rollups.length >= 1);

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
      if (id === "district-dignity-rollup-form") {
        return {
          elements: { districtId: { value: "DIST-GBN-01" }, centerIds: { value: "CTR-07A,CTR-07B" } },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "district-dignity-rollup-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "district-dignity-rollup-status") return statusEl;
      return null;
    },
  };

  attachDistrictRollupHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_district_rollup_queue") || "[]").length, 1);

  const flushed = await flushOfflineDistrictRollupQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_district_rollup_queue") || "[]").length, 0);

  console.log("G137_DISTRICT_ROLLUP_HTTP_PASS", rollup.rollup_sha256.slice(0, 12), listed.rollups.length);
} finally {
  await app.close();
}
