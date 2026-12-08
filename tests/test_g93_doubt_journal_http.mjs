import assert from "node:assert/strict";
import {
  attachDoubtJournalHandlers,
  flushOfflineDoubtQueue,
  recordOfflineStudentDoubt,
  renderStudentDoubtJournalCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Test Interactive PWA Markup (Form, Inputs, Button, Status Container)
const cardHtml = renderStudentDoubtJournalCard({ studentId: "STU-G93-01", chapterId: "SCI_CH08" });
assert.ok(cardHtml.includes("<form id=\"doubt-journal-form\""));
assert.ok(cardHtml.includes("name=\"doubtText\""));
assert.ok(cardHtml.includes("name=\"studentId\""));
assert.ok(cardHtml.includes("id=\"doubt-journal-status\""));

// 2. Test PWA recordOfflineStudentDoubt logic (anti-dummy: empty text must fail)
const state = {};
const emptyRes = recordOfflineStudentDoubt(state, { studentId: "STU-G93-01", chapterId: "SCI_CH08", doubtText: "  " });
assert.equal(emptyRes.ok, false);
assert.equal(emptyRes.error, "EMPTY_DOUBT_TEXT");

const dRes = recordOfflineStudentDoubt(state, {
  studentId: "STU-G93-01",
  chapterId: "SCI_CH08",
  doubtText: "Why does pressure increase when area decreases?",
});
assert.equal(dRes.ok, true);
assert.equal(dRes.totalDoubts, 1);
assert.equal(dRes.latestEntry.zeroSpoiler, true);

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("student-doubt-journal-card"));

// 3. Test attachDoubtJournalHandlers offline queue (anti-dummy: network fail -> enqueue)
let syncCalled = false;
const fakeStorage = (() => {
  const store = {};
  return {
    getItem: (k) => store[k] ?? null,
    setItem: (k, v) => { store[k] = v; },
  };
})();
const failFetch = async () => { throw new Error("OFFLINE"); };
const fakeDoc = (() => {
  const handlers = {};
  const els = {
    "doubt-journal-form": {
      elements: { studentId: { value: "STU-G93-01" }, chapterId: { value: "SCI_CH08" }, doubtText: { value: "What is pressure?" } },
      addEventListener: (ev, fn) => { handlers[ev] = fn; },
    },
    "doubt-journal-status": { textContent: "" },
    "doubt-broadcast-form": null,
    "doubt-broadcast-sync-btn": null,
  };
  return { getElementById: (id) => els[id] ?? null, _trigger: (el, ev) => handlers[ev]?.({ preventDefault: () => {} }) };
})();
attachDoubtJournalHandlers(fakeDoc, failFetch, fakeStorage, "");
await fakeDoc._trigger("doubt-journal-form", "submit");
const queue = JSON.parse(fakeStorage.getItem("aasha_doubt_journal_queue") || "[]");
assert.ok(queue.length >= 1, "Offline queue must contain the enqueued doubt");
assert.equal(queue[0].endpoint, "/api/student/doubt-journal");
assert.equal(queue[0].payload.studentId, "STU-G93-01");

// 4. Test flushOfflineDoubtQueue drains on successful server
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  const flushed = await flushOfflineDoubtQueue(globalThis.fetch, fakeStorage, base);
  assert.ok(flushed.synced >= 1, "Queue flush must sync at least 1 queued doubt");

  // 5. Test Live Fastify HTTP /api/student/doubt-journal (negative: empty doubtText -> 400)
  const badRes = await fetch(`${base}/api/student/doubt-journal`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G93-01", chapterId: "SCI_CH08", doubtText: "" }),
  });
  assert.ok(badRes.status === 400 || badRes.status === 422, "Empty doubtText must be rejected");

  // 6. Test Live Fastify HTTP /api/student/doubt-journal (positive flow)
  const postRes = await fetch(`${base}/api/student/doubt-journal`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      studentId: "STU-G93-02",
      chapterId: "SCI_CH08",
      doubtText: "Why does pressure increase when area decreases?",
    }),
  });
  assert.equal(postRes.status, 200);
  const posted = await postRes.json();
  assert.equal(posted.status, "ok");
  assert.equal(posted.zeroSpoiler, true);
  assert.ok(posted.doubt_sha256.length > 32);

  const getRes = await fetch(`${base}/api/student/doubt-journal/STU-G93-02`);
  assert.equal(getRes.status, 200);
  const fetched = await getRes.json();
  assert.ok(fetched.entries.length >= 1);
  console.log("G93_DOUBT_JOURNAL_INTERACTIVE_PASS", posted.doubt_sha256.slice(0, 12), fetched.entries.length);
} finally {
  await app.close();
}
