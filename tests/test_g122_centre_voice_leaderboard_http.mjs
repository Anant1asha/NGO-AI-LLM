import assert from "node:assert/strict";
import {
  attachVoiceLeaderboardHandlers,
  buildVoiceLeaderboardSummary,
  flushOfflineVoiceLeaderboardQueue,
  renderTeacherCohortDashboard,
  renderVoiceEloLeaderboardCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildVoiceLeaderboardSummary({
  centerId: "CTR-03",
  weekId: "2026-W48",
  topStudentId: "STU-G121-A",
  topElo: 1232,
});
assert.equal(summary.ok, true);

const cardHtml = renderVoiceEloLeaderboardCard(summary);
assert.ok(cardHtml.includes("<form id=\"voice-elo-leaderboard-form\""));
assert.ok(cardHtml.includes("id=\"voice-elo-leaderboard-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("voice-elo-leaderboard-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing centerId
  const badRes = await fetch(`${base}/api/teacher/voice-elo-leaderboard`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", weekId: "2026-W48", topStudentId: "STU-A", topElo: 1232 }),
  });
  assert.equal(badRes.status, 400);

  // Valid leaderboard export
  const postRes = await fetch(`${base}/api/teacher/voice-elo-leaderboard`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-03",
      weekId: "2026-W48",
      topStudentId: "STU-G121-A",
      topElo: 1232,
      playerCount: 18,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.offlineOnly, true);
  assert.ok(created.leaderboard_sha256.length > 32);

  // Fetch centre voice leaderboards
  const getRes = await fetch(`${base}/api/teacher/CTR-03/voice-elo-leaderboards`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.leaderboards.length >= 1);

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
      if (id === "voice-elo-leaderboard-form") {
        return {
          elements: {
            centerId: { value: "CTR-03" },
            weekId: { value: "2026-W49" },
            topStudentId: { value: "STU-G121-B" },
            topElo: { value: "1248" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "voice-elo-leaderboard-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "voice-elo-leaderboard-status") return statusEl;
      return null;
    },
  };

  attachVoiceLeaderboardHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_voice_leaderboard_queue") || "[]").length, 1);

  const flushed = await flushOfflineVoiceLeaderboardQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_voice_leaderboard_queue") || "[]").length, 0);

  console.log("G122_VOICE_LEADERBOARD_HTTP_PASS", created.leaderboard_sha256.slice(0, 12), listed.leaderboards.length);
} finally {
  await app.close();
}
