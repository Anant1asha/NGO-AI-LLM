import assert from "node:assert/strict";
import {
  attachPeerArenaHandlers,
  flushOfflinePeerArenaQueue,
  mergeOfflinePeerChallengeResult,
  renderOfflinePeerChallengeAcceptanceCard,
  renderOfflinePeerArenaChallengeCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Test Interactive PWA Markup (Forms, Inputs, Buttons, Status Containers)
const challengeHtml = renderOfflinePeerArenaChallengeCard({ challengerId: "STU-G96-01", chapterId: "SCI_CH08" });
assert.ok(challengeHtml.includes("<form id=\"peer-arena-challenge-form\""));
assert.ok(challengeHtml.includes("name=\"targetScorePct\""));

const acceptHtml = renderOfflinePeerChallengeAcceptanceCard({
  inviteCode: "ARENA-SCI_CH08-60FPS",
  challengerId: "STU-G96-01",
  responderId: "STU-G96-02",
  responderScorePct: 92,
});
assert.ok(acceptHtml.includes("<form id=\"peer-arena-accept-form\""));
assert.ok(acceptHtml.includes("id=\"peer-arena-sync-queue-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("offline-peer-challenge-acceptance-card"));

const merged = mergeOfflinePeerChallengeResult({
  inviteCode: "ARENA-SCI_CH08-60FPS",
  challengerId: "STU-G96-01",
  challengerScorePct: 84,
  responderId: "STU-G96-02",
  responderScorePct: 92,
  chapterId: "SCI_CH08",
});
assert.equal(merged.winnerId, "STU-G96-02");

// 2. Test Live Fastify HTTP + Negative 400/409 Validation + Interactive DOM Offline Queue Flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Create challenge
  const challengeRes = await fetch(`${base}/api/student/peer-arena-challenge`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      challengerId: "STU-G96-01",
      chapterId: "SCI_CH08",
      genreId: "GENRE-PHY-MATTERJS-LAB",
      targetScorePct: 84,
    }),
  });
  assert.equal(challengeRes.status, 200);
  const challenge = await challengeRes.json();

  // Negative 400: out-of-bounds score
  const badScoreRes = await fetch(`${base}/api/student/peer-arena-accept`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      inviteCode: challenge.inviteCode,
      responderId: "STU-G96-02",
      responderScorePct: 120,
      chapterId: "SCI_CH08",
    }),
  });
  assert.equal(badScoreRes.status, 400);

  // Valid acceptance
  const acceptRes = await fetch(`${base}/api/student/peer-arena-accept`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      inviteCode: challenge.inviteCode,
      responderId: "STU-G96-02",
      responderScorePct: 92,
      chapterId: "SCI_CH08",
    }),
  });
  assert.equal(acceptRes.status, 200);
  const accepted = await acceptRes.json();
  assert.equal(accepted.winnerId, "STU-G96-02");

  // Negative 409: duplicate acceptance for same (inviteCode, responderId)
  const dupRes = await fetch(`${base}/api/student/peer-arena-accept`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      inviteCode: challenge.inviteCode,
      responderId: "STU-G96-02",
      responderScorePct: 95,
      chapterId: "SCI_CH08",
    }),
  });
  assert.equal(dupRes.status, 409);

  // Aggregated scoreboard check
  const boardRes = await fetch(`${base}/api/student/peer-arena-scoreboard/SCI_CH08`);
  assert.equal(boardRes.status, 200);
  const board = await boardRes.json();
  assert.ok(board.totalMatches >= 1);
  assert.equal(board.topScorer, "STU-G96-02");

  // Interactive DOM + offline queue fallback & flush test using minimal in-memory DOM/storage
  const memStore = new Map();
  const storage = {
    getItem: (k) => memStore.get(k) ?? null,
    setItem: (k, v) => memStore.set(k, String(v)),
  };
  const listeners = {};
  const statusEl = { textContent: "" };
  const formStub = (id, elements) => ({
    id,
    elements,
    addEventListener: (ev, fn) => { listeners[`${id}:${ev}`] = fn; },
  });
  const docStub = {
    getElementById: (id) => {
      if (id === "peer-arena-challenge-form") {
        return formStub(id, {
          challengerId: { value: "STU-G96-03" },
          chapterId: { value: "SCI_CH08" },
          genreId: { value: "GENRE-CRICKET-STRATEGY-ARENA" },
          targetScorePct: { value: "88" },
        });
      }
      if (id === "peer-arena-accept-form") {
        return formStub(id, {
          inviteCode: { value: challenge.inviteCode },
          challengerId: { value: "STU-G96-01" },
          challengerScorePct: { value: "84" },
          responderId: { value: "STU-G96-04" },
          responderScorePct: { value: "91" },
          chapterId: { value: "SCI_CH08" },
        });
      }
      if (id === "peer-arena-sync-queue-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "peer-arena-accept-status" || id === "peer-arena-challenge-status") {
        return statusEl;
      }
      return null;
    },
  };

  // Simulate offline submit -> queued in storage
  const offlineFetch = async () => { throw new Error("OFFLINE"); };
  attachPeerArenaHandlers(docStub, offlineFetch, storage, base);
  await listeners["peer-arena-accept-form:submit"]({ preventDefault: () => {} });
  const queued = JSON.parse(storage.getItem("aasha_peer_arena_queue") || "[]");
  assert.equal(queued.length, 1);

  // Now flush queued item against live Fastify server
  const flushed = await flushOfflinePeerArenaQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_peer_arena_queue") || "[]").length, 0);

  console.log("G96_INTERACTIVE_OFFLINE_HTTP_PASS", accepted.acceptance_sha256.slice(0, 12), board.totalMatches);
} finally {
  await app.close();
}
