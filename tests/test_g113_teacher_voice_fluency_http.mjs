import assert from "node:assert/strict";
import {
  attachTeacherVoiceFluencyHandlers,
  buildTeacherVoiceFluencySummary,
  flushOfflineVoiceFluencyQueue,
  renderTeacherCohortDashboard,
  renderTeacherVoiceFluencyCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildTeacherVoiceFluencySummary({
  centerId: "CTR-G113-01",
  quizId: "VQZ-CH07-N4",
  avgScorePct: 88,
});
assert.equal(summary.ok, true);
assert.equal(summary.fluencyTier, "FLUENCY_MASTERED");

const cardHtml = renderTeacherVoiceFluencyCard(summary);
assert.ok(cardHtml.includes("<form id=\"teacher-voice-fluency-form\""));
assert.ok(cardHtml.includes("id=\"teacher-fluency-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("teacher-voice-fluency-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite aggregation + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Seed voice attempt via G112
  await fetch(`${base}/api/student/voice-phoneme-attempt`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G113-01",
      quizId: "VQZ-G113-N4",
      expectedTokens: ["समान", "हर"],
      spokenTokens: ["समान", "हर"],
    }),
  });

  // Negative 400: missing centerId
  const badRes = await fetch(`${base}/api/teacher/voice-fluency-report`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "", quizId: "VQZ-G113-N4" }),
  });
  assert.equal(badRes.status, 400);

  // Valid fluency report
  const postRes = await fetch(`${base}/api/teacher/voice-fluency-report`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G113-01", quizId: "VQZ-G113-N4" }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.fluencyTier, "FLUENCY_MASTERED");
  assert.ok(created.fluency_report_sha256.length > 32);

  // List reports
  const getRes = await fetch(`${base}/api/teacher/CTR-G113-01/voice-fluency-reports`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.masteredCount >= 1);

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
      if (id === "teacher-voice-fluency-form") {
        return {
          elements: {
            centerId: { value: "CTR-G113-01" },
            quizId: { value: "VQZ-G113-N4" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "teacher-fluency-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "teacher-voice-fluency-status") return statusEl;
      return null;
    },
  };

  attachTeacherVoiceFluencyHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_voice_fluency_queue") || "[]").length, 1);

  const flushed = await flushOfflineVoiceFluencyQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_voice_fluency_queue") || "[]").length, 0);

  console.log("G113_VOICE_FLUENCY_HTTP_PASS", created.fluency_report_sha256.slice(0, 12), listed.masteredCount);
} finally {
  await app.close();
}
