import assert from "node:assert/strict";
import {
  attachDoubtJournalHandlers,
  flushOfflineDoubtQueue,
  buildTeacherDoubtBroadcast,
  renderTeacherCohortDashboard,
  renderTeacherDoubtBroadcastCard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Test Interactive PWA Markup (Form, Inputs, Buttons, Sync Button, Status Container)
const cardHtml = renderTeacherDoubtBroadcastCard({ chapterId: "SCI_CH08", doubtsResolvedCount: 4 });
assert.ok(cardHtml.includes("<form id=\"doubt-broadcast-form\""));
assert.ok(cardHtml.includes("name=\"broadcastMessage\""));
assert.ok(cardHtml.includes("id=\"doubt-broadcast-sync-btn\""));
assert.ok(cardHtml.includes("id=\"doubt-broadcast-status\""));
assert.ok(cardHtml.includes("SCI_CH08"));

// 2. Test buildTeacherDoubtBroadcast logic (anti-dummy: broadcastMessage field propagated)
const b = buildTeacherDoubtBroadcast({ chapterId: "SCI_CH08", doubtsResolvedCount: 4, broadcastMessage: "Smaller area → more pressure." });
assert.equal(b.ok, true);
assert.equal(b.doubtsResolvedCount, 4);
assert.equal(b.broadcastMessage, "Smaller area → more pressure.");

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("teacher-doubt-broadcast-card"));

// 3. Test attachDoubtJournalHandlers broadcast form offline queue (anti-dummy: network fail -> enqueue)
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
    "doubt-journal-form": null,
    "doubt-journal-status": null,
    "doubt-broadcast-form": {
      elements: {
        chapterId: { value: "SCI_CH08" },
        doubtsResolvedCount: { value: "3" },
        broadcastMessage: { value: "Smaller area yields higher pressure." },
      },
      addEventListener: (ev, fn) => { handlers[`broadcast:${ev}`] = fn; },
    },
    "doubt-broadcast-status": { textContent: "" },
    "doubt-broadcast-sync-btn": {
      addEventListener: (ev, fn) => { handlers[`syncbtn:${ev}`] = fn; },
    },
  };
  return { getElementById: (id) => els[id] ?? null, _trigger: (key, ev) => handlers[key]?.({ preventDefault: () => {} }) };
})();
attachDoubtJournalHandlers(fakeDoc, failFetch, fakeStorage, "");
await fakeDoc._trigger("broadcast:submit", "submit");
const queue = JSON.parse(fakeStorage.getItem("aasha_doubt_journal_queue") || "[]");
assert.ok(queue.length >= 1, "Offline queue must contain the enqueued broadcast");
assert.equal(queue[0].endpoint, "/api/teacher/doubt-broadcast");
assert.equal(queue[0].payload.chapterId, "SCI_CH08");

// 4. Test flushOfflineDoubtQueue drains on successful server + Sync Queue button flow
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  const flushed = await flushOfflineDoubtQueue(globalThis.fetch, fakeStorage, base);
  assert.ok(flushed.synced >= 1, "Queue flush must sync at least 1 queued broadcast");

  // 5. Negative: missing bilingual clarification -> 400
  const badRes = await fetch(`${base}/api/teacher/doubt-broadcast`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ chapterId: "SCI_CH08", doubtsResolvedCount: 1, clarificationEn: "", clarificationHi: "" }),
  });
  assert.ok(badRes.status === 400 || badRes.status === 422, "Missing bilingual clarification must be rejected");

  // 6. Positive: full broadcast
  const postRes = await fetch(`${base}/api/teacher/doubt-broadcast`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      chapterId: "SCI_CH08",
      doubtsResolvedCount: 3,
      clarificationEn: "Smaller area yields higher pressure.",
      clarificationHi: "कम क्षेत्रफल पर अधिक दाब बनता है।",
    }),
  });
  assert.equal(postRes.status, 200);
  const posted = await postRes.json();
  assert.equal(posted.status, "ok");
  assert.equal(posted.offlineOnly, true);
  assert.ok(posted.broadcast_sha256.length > 32);

  const getRes = await fetch(`${base}/api/teacher/doubt-broadcast/SCI_CH08`);
  assert.equal(getRes.status, 200);
  const fetched = await getRes.json();
  assert.ok(fetched.broadcasts.length >= 1);
  console.log("G94_DOUBT_BROADCAST_INTERACTIVE_PASS", posted.broadcast_sha256.slice(0, 12), fetched.broadcasts.length);
} finally {
  await app.close();
}
