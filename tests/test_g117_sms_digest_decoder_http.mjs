import assert from "node:assert/strict";
import {
  attachSmsDecoderHandlers,
  flushOfflineSmsDecoderQueue,
  parseSolarVoiceSmsPayload,
  renderSmsDigestDecoderCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

const SAMPLE_SMS = "AASHA|UP-GBN-01|C=2|L=100|AVG=84.4%|DISTRICT_FLUENCY_GREEN";

// 1. Verify interactive PWA card markup & parser
const parsed = parseSolarVoiceSmsPayload(SAMPLE_SMS);
assert.equal(parsed.ok, true);
assert.equal(parsed.districtId, "UP-GBN-01");
assert.equal(parsed.tierConsistent, true);

const cardHtml = renderSmsDigestDecoderCard({ smsPayload: SAMPLE_SMS });
assert.ok(cardHtml.includes("<form id=\"sms-digest-decoder-form\""));
assert.ok(cardHtml.includes("id=\"sms-digest-decoder-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("sms-digest-decoder-card"));

// 2. Live Fastify HTTP + negative 400 + SQLite save + interactive DOM offline queue flush
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: malformed SMS
  const badRes = await fetch(`${base}/api/district/decode-solar-voice-sms`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ smsPayload: "CORRUPT_SMS" }),
  });
  assert.equal(badRes.status, 400);

  // Valid decode & verify
  const postRes = await fetch(`${base}/api/district/decode-solar-voice-sms`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ smsPayload: SAMPLE_SMS }),
  });
  assert.equal(postRes.status, 200);
  const created = await postRes.json();
  assert.equal(created.tierConsistent, true);
  assert.equal(created.offlineOnly, true);
  assert.ok(created.decoded_sha256.length > 32);

  // Fetch decoded verifications
  const getRes = await fetch(`${base}/api/district/UP-GBN-01/decoded-solar-sms`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.verifications.length >= 1);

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
      if (id === "sms-digest-decoder-form") {
        return {
          elements: { smsPayload: { value: SAMPLE_SMS } },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "sms-digest-decoder-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "sms-digest-decoder-status") return statusEl;
      return null;
    },
  };

  attachSmsDecoderHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_sms_decoder_queue") || "[]").length, 1);

  const flushed = await flushOfflineSmsDecoderQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_sms_decoder_queue") || "[]").length, 0);

  console.log("G117_SMS_DECODER_HTTP_PASS", created.decoded_sha256.slice(0, 12), listed.verifications.length);
} finally {
  await app.close();
}
