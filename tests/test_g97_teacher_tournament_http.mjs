import assert from "node:assert/strict";
import {
  attachTeacherTournamentHandlers,
  buildTeacherArenaTournamentSummary,
  flushOfflineTournamentQueue,
  renderTeacherArenaTournamentCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildTeacherArenaTournamentSummary({
  centerId: "CTR-G97-01",
  chapterId: "SCI_CH08",
  participants: ["STU-01", "STU-02", "STU-03"],
});
assert.equal(summary.ok, true);
assert.equal(summary.participantCount, 3);

const cardHtml = renderTeacherArenaTournamentCard(summary);
assert.ok(cardHtml.includes("<form id=\"teacher-arena-tournament-form\""));
assert.ok(cardHtml.includes("id=\"teacher-tournament-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("teacher-arena-tournament-card"));

// 2. Live Fastify HTTP + negative 400/404 + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: fewer than 2 unique participants
  const badRes = await fetch(`${base}/api/teacher/arena-tournament`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G97-01", chapterId: "SCI_CH08", participants: ["STU-01"] }),
  });
  assert.equal(badRes.status, 400);

  // Create tournament
  const createRes = await fetch(`${base}/api/teacher/arena-tournament`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      centerId: "CTR-G97-01",
      chapterId: "SCI_CH08",
      participants: ["STU-01", "STU-02"],
      genreId: "GENRE-CRICKET-STRATEGY-ARENA",
    }),
  });
  assert.equal(createRes.status, 200);
  const created = await createRes.json();
  assert.equal(created.status, "ok");
  assert.ok(created.tournament_sha256.length > 32);

  // Negative 404: unknown tournament advance
  const missingRes = await fetch(`${base}/api/teacher/arena-tournament/advance`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ tournamentId: "TOURN-NONE", matchId: "M1", winnerId: "STU-01" }),
  });
  assert.equal(missingRes.status, 404);

  // Advance valid match winner
  const advRes = await fetch(`${base}/api/teacher/arena-tournament/advance`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      tournamentId: created.tournamentId,
      matchId: "M1",
      winnerId: "STU-02",
      winnerScorePct: 94,
    }),
  });
  assert.equal(advRes.status, 200);
  const advanced = await advRes.json();
  assert.equal(advanced.championId, "STU-02");

  // List tournaments
  const listRes = await fetch(`${base}/api/teacher/arena-tournaments/CTR-G97-01`);
  assert.equal(listRes.status, 200);
  const listed = await listRes.json();
  assert.ok(listed.tournaments.length >= 1);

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
      if (id === "teacher-arena-tournament-form") {
        return {
          elements: {
            centerId: { value: "CTR-G97-01" },
            chapterId: { value: "SCI_CH08" },
            participantsCsv: { value: "STU-10,STU-11,STU-12" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "teacher-tournament-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "teacher-arena-tournament-status") {
        return statusEl;
      }
      return null;
    },
  };

  attachTeacherTournamentHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_teacher_tournament_queue") || "[]").length, 1);

  const flushed = await flushOfflineTournamentQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_teacher_tournament_queue") || "[]").length, 0);

  console.log("G97_TOURNAMENT_INTERACTIVE_HTTP_PASS", created.tournament_sha256.slice(0, 12), listed.tournaments.length);
} finally {
  await app.close();
}
