import assert from "node:assert/strict";
import {
  attachDignityBriefHandlers,
  buildDignityBoardBriefSummary,
  flushOfflineDignityBriefQueue,
  renderDignityBoardBriefCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildDignityBoardBriefSummary({ centerId: "CTR-06" });
assert.equal(summary.ok, true);

const cardHtml = renderDignityBoardBriefCard(summary);
assert.ok(cardHtml.includes("<form id=\"dignity-board-brief-form\""));
assert.ok(cardHtml.includes("id=\"dignity-board-brief-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("dignity-board-brief-card"));

// 2. Live Fastify HTTP + negative 400/404 + full G131->G136 flow + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: empty centerId
  const bad400 = await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "" }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: centre with zero G135 exports
  const bad404 = await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-NO-EXPORT-99" }),
  });
  assert.equal(bad404.status, 404);

  // Seed G131 -> G132 -> G133 -> G134 -> G135 for CTR-06
  assert.equal((await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-06", studentId: "STU-G136-01", sessionDate: "2026-11-29", attendanceStatus: "PRESENT" }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-06", studentId: "STU-G136-01", streakDays: 7 }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G136-01", centerId: "CTR-06", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G136-01", centerId: "CTR-06", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);

  assert.equal((await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-06" }),
  })).status, 200);

  // Execute G136 dignity board brief
  const r136 = await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-06" }),
  });
  assert.equal(r136.status, 200);
  const brief = await r136.json();
  assert.equal(brief.offlineOnly, true);
  assert.ok(brief.storyHi.includes("गरिमा के साथ सीखना"));
  assert.ok(brief.storyEn.includes("not charity"));
  assert.equal(brief.brief_sha256.length, 64);

  // Fetch centre briefs
  const getRes = await fetch(`${base}/api/center/CTR-06/dignity-board-briefs`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.briefs.length >= 1);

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
      if (id === "dignity-board-brief-form") {
        return {
          elements: { centerId: { value: "CTR-06" } },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "dignity-board-brief-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "dignity-board-brief-status") return statusEl;
      return null;
    },
  };

  attachDignityBriefHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_dignity_brief_queue") || "[]").length, 1);

  const flushed = await flushOfflineDignityBriefQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_dignity_brief_queue") || "[]").length, 0);

  console.log("G136_DIGNITY_BRIEF_HTTP_PASS", brief.brief_sha256.slice(0, 12), listed.briefs.length);
} finally {
  await app.close();
}
