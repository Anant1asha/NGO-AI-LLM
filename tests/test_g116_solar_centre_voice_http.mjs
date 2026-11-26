import assert from "node:assert/strict";
import {
  attachSolarVoiceDigestHandlers,
  buildSolarVoiceDigestSummary,
  flushOfflineSolarVoiceDigestQueue,
  renderSolarVoiceDigestCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildSolarVoiceDigestSummary({
  districtId: "UP-GBN-01",
  centreCount: 2,
  totalLearners: 100,
  districtAvgScorePct: 84.4,
});
assert.equal(summary.ok, true);
assert.equal(summary.withinSms160b, true);

const cardHtml = renderSolarVoiceDigestCard(summary);
assert.ok(cardHtml.includes("<form id=\"solar-voice-digest-form\""));
assert.ok(cardHtml.includes("id=\"solar-voice-digest-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("solar-voice-digest-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing districtId
  const badRes = await fetch(`${base}/api/district/solar-voice-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "", centreCount: 2, totalLearners: 100, districtAvgScorePct: 84.4 }),
  });
  assert.equal(badRes.status, 400);

  // Valid digest save
  const postRes = await fetch(`${base}/api/district/solar-voice-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      districtId: "UP-GBN-01",
      centreCount: 2,
      totalLearners: 100,
      districtAvgScorePct: 84.4,
    }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.withinSms160b, true);
  assert.equal(created.offlineOnly, true);
  assert.ok(created.voice_digest_sha256.length > 32);

  // Fetch district solar voice digests
  const getRes = await fetch(`${base}/api/district/UP-GBN-01/solar-voice-digests`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.digests.length >= 1);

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
      if (id === "solar-voice-digest-form") {
        return {
          elements: {
            districtId: { value: "UP-GBN-01" },
            centreCount: { value: "3" },
            totalLearners: { value: "145" },
            districtAvgScorePct: { value: "87.2" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "solar-voice-digest-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "solar-voice-digest-status") return statusEl;
      return null;
    },
  };

  attachSolarVoiceDigestHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_solar_voice_digest_queue") || "[]").length, 1);

  const flushed = await flushOfflineSolarVoiceDigestQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_solar_voice_digest_queue") || "[]").length, 0);

  console.log("G116_SOLAR_VOICE_DIGEST_HTTP_PASS", created.voice_digest_sha256.slice(0, 12), listed.digests.length);
} finally {
  await app.close();
}
