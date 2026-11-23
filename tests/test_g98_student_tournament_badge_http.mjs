import assert from "node:assert/strict";
import {
  attachStudentTournamentBadgeHandlers,
  buildStudentTournamentBadgeSummary,
  flushOfflineBadgeMintQueue,
  renderStudentTournamentBadgeCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildStudentTournamentBadgeSummary({
  studentId: "STU-G98-01",
  tournamentId: "TOURN-CTR01-SCI-4",
  chapterId: "SCI_CH08",
  rankPosition: 1,
  scorePct: 95,
});
assert.equal(summary.ok, true);
assert.equal(summary.badgeTier, "GOLD_SEVA_CHAMPION");

const cardHtml = renderStudentTournamentBadgeCard(summary);
assert.ok(cardHtml.includes("<form id=\"student-tournament-badge-form\""));
assert.ok(cardHtml.includes("id=\"student-badge-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("student-tournament-badge-card"));

// 2. Live Fastify HTTP + negative 400/409 + interactive DOM offline queue flush
const app = buildServer();
const tournId = `TOURN-G98-${Date.now()}`;
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: score > 100
  const badRes = await fetch(`${base}/api/student/tournament-badge-mint`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G98-01",
      tournamentId: tournId,
      chapterId: "SCI_CH08",
      rankPosition: 1,
      scorePct: 110,
    }),
  });
  assert.equal(badRes.status, 400);

  // Valid mint
  const mintRes = await fetch(`${base}/api/student/tournament-badge-mint`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G98-01",
      tournamentId: tournId,
      chapterId: "SCI_CH08",
      rankPosition: 1,
      scorePct: 95,
    }),
  });
  assert.equal(mintRes.status, 200);
  const minted = await mintRes.json();
  assert.equal(minted.badgeTier, "GOLD_SEVA_CHAMPION");
  assert.ok(minted.badge_sha256.length > 32);

  // Negative 409: duplicate mint for same (tournamentId, studentId)
  const dupRes = await fetch(`${base}/api/student/tournament-badge-mint`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G98-01",
      tournamentId: tournId,
      chapterId: "SCI_CH08",
      rankPosition: 1,
      scorePct: 95,
    }),
  });
  assert.equal(dupRes.status, 409);

  // Fetch student badges
  const listRes = await fetch(`${base}/api/student/STU-G98-01/tournament-badges`);
  assert.equal(listRes.status, 200);
  const listed = await listRes.json();
  assert.ok(listed.badges.length >= 1);
  assert.ok(listed.goldCount >= 1);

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
      if (id === "student-tournament-badge-form") {
        return {
          elements: {
            studentId: { value: "STU-G98-02" },
            tournamentId: { value: tournId },
            chapterId: { value: "SCI_CH08" },
            rankPosition: { value: "2" },
            scorePct: { value: "89" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "student-badge-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "student-tournament-badge-status") {
        return statusEl;
      }
      return null;
    },
  };

  attachStudentTournamentBadgeHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_student_badge_queue") || "[]").length, 1);

  const flushed = await flushOfflineBadgeMintQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_student_badge_queue") || "[]").length, 0);

  console.log("G98_BADGE_MINT_INTERACTIVE_HTTP_PASS", minted.badge_sha256.slice(0, 12), listed.goldCount);
} finally {
  await app.close();
}
