import assert from "node:assert/strict";
import {
  mergeOfflinePeerChallengeResult,
  renderOfflinePeerChallengeAcceptanceCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Test PWA Offline Peer Challenge Acceptance & Score Merge Card
const merged = mergeOfflinePeerChallengeResult({
  inviteCode: "ARENA-SCI_CH08-60FPS",
  challengerId: "STU-G96-01",
  challengerScorePct: 84,
  responderId: "STU-G96-02",
  responderScorePct: 92,
  chapterId: "SCI_CH08",
});
assert.equal(merged.ok, true);
assert.equal(merged.winnerId, "STU-G96-02");
assert.equal(merged.offlineOnly, true);

const cardHtml = renderOfflinePeerChallengeAcceptanceCard({
  inviteCode: "ARENA-SCI_CH08-60FPS",
  challengerId: "STU-G96-01",
  responderId: "STU-G96-02",
  responderScorePct: 92,
});
assert.ok(cardHtml.includes("offline-peer-challenge-acceptance-card"));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("offline-peer-challenge-acceptance-card"));

// 2. Test Live Fastify HTTP /api/student/peer-arena-accept & scoreboard
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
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
  assert.equal(accepted.status, "ok");
  assert.equal(accepted.winnerId, "STU-G96-02");
  assert.equal(accepted.offlineOnly, true);
  assert.ok(accepted.acceptance_sha256.length > 32);

  const boardRes = await fetch(`${base}/api/student/peer-arena-scoreboard/SCI_CH08`);
  assert.equal(boardRes.status, 200);
  const board = await boardRes.json();
  assert.ok(board.matches.length >= 1);
  console.log("G96_PEER_ACCEPTANCE_HTTP_PASS", accepted.acceptance_sha256.slice(0, 12), board.matches.length);
} finally {
  await app.close();
}
