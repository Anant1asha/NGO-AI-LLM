import assert from "node:assert/strict";
import {
  attachColdBootKitHandlers,
  buildColdBootKitSummary,
  flushOfflineColdBootKitQueue,
  renderColdBootKitCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildColdBootKitSummary({
  kitId: "USB-KIT-17",
  centerId: "CTR-17",
  districtId: "DIST-GBN-17",
  targetDeviceTier: "SMARTPHONE_5G_4GB",
});
assert.equal(summary.ok, true);

const cardHtml = renderColdBootKitCard(summary);
assert.ok(cardHtml.includes("<form id=\"cold-boot-kit-form\""));
assert.ok(cardHtml.includes("id=\"cold-boot-kit-sync-btn\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("cold-boot-kit-card"));

// 2. Live Fastify HTTP + negative 400/404 + full G131->G146->G147 cold-boot manifest + interactive DOM offline queue
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: oversized bundle file > 20 MiB
  const bad400 = await fetch(`${base}/api/center/cold-boot-kit-manifest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-17",
      centerId: "CTR-17",
      districtId: "DIST-GBN-17",
      targetDeviceTier: "SMARTPHONE_5G_4GB",
      bundleFiles: [{ name: "huge.html", sizeBytes: 25000000 }],
    }),
  });
  assert.equal(bad400.status, 400);

  // Negative 404: missing G146 release gate
  const bad404 = await fetch(`${base}/api/center/cold-boot-kit-manifest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-17",
      centerId: "CTR-MISSING-99",
      districtId: "DIST-MISSING-99",
      targetDeviceTier: "SMARTPHONE_5G_4GB",
      bundleFiles: [{ name: "Fractions_v5.html", sizeBytes: 6737167 }],
    }),
  });
  assert.equal(bad404.status, 404);

  // Seed G131-G146 for CTR-17 / DIST-GBN-17
  assert.equal((await fetch(`${base}/api/teacher/attendance-qr-checkin`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-17", studentId: "STU-G147-01", sessionDate: "2026-12-01", attendanceStatus: "PRESENT" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/attendance-streak-seva-xp`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-17", studentId: "STU-G147-01", streakDays: 7 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/parent/attendance-streak-digest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G147-01", centerId: "CTR-17", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G147-01", centerId: "CTR-17", streakDays: 7, sevaXpAwarded: 105 }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/attendance-cohort-export`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-17" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/dignity-board-brief`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-17" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/dignity-equity-rollup`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-17", centerIds: ["CTR-17"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/attendance-to-board-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ districtId: "DIST-GBN-17", centerId: "CTR-17", studentId: "STU-G147-01" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/curriculum/hachi-og-index`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ graphId: "OG-FRACTIONS-17", centerId: "CTR-17", nodeIds: ["N1_PARTS", "N2_EQUIV"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/hachi-og-mastery-trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G147-01", graphId: "OG-FRACTIONS-17", centerId: "CTR-17", masteredNodes: ["N1_PARTS"] }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/student/og-remediation-worksheet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G147-01", graphId: "OG-FRACTIONS-17", centerId: "CTR-17" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/center/og-curriculum-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G147-01", graphId: "OG-FRACTIONS-17", centerId: "CTR-17" }),
  })).status, 200);
  const pktRes = await fetch(`${base}/api/center/solar-og-delta-packet`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-17" }),
  });
  const pkt = await pktRes.json();
  assert.equal((await fetch(`${base}/api/district/solar-og-delta-receive`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      receiverNodeId: "DIST-GBN-17",
      centerId: "CTR-17",
      payloadGzipB64: pkt.payloadGzipB64,
      expectedDeltaSha256: pkt.delta_packet_sha256,
    }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/district/solar-p2p-sync-e2e-certify`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-17", receiverNodeId: "DIST-GBN-17" }),
  })).status, 200);
  assert.equal((await fetch(`${base}/api/release/dec2026-mvp-gate`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      releaseTag: "MVP-2026-12-31-RC1",
      districtId: "DIST-GBN-17",
      centerId: "CTR-17",
      maxHtmlBytes: 6737167,
    }),
  })).status, 200);

  // Execute G147 Cold-Boot Kit Manifest
  const r147 = await fetch(`${base}/api/center/cold-boot-kit-manifest`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      kitId: "USB-KIT-17",
      centerId: "CTR-17",
      districtId: "DIST-GBN-17",
      targetDeviceTier: "SMARTPHONE_5G_4GB",
      bundleFiles: [
        { name: "Fractions_v5.html", sizeBytes: 6737167 },
        { name: "teas_content.db.gz", sizeBytes: 1200000 },
      ],
    }),
  });
  assert.equal(r147.status, 200);
  const manifest = await r147.json();
  assert.equal(manifest.offlineOnly, true);
  assert.equal(manifest.fileCount, 2);
  assert.equal(manifest.cold_boot_manifest_sha256.length, 64);

  // Fetch centre manifests
  const getRes = await fetch(`${base}/api/center/CTR-17/cold-boot-kit-manifests`);
  assert.equal(getRes.status, 200);
  const listed = await getRes.json();
  assert.ok(listed.manifests.length >= 1);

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
      if (id === "cold-boot-kit-form") {
        return {
          elements: {
            kitId: { value: "USB-KIT-17" },
            centerId: { value: "CTR-17" },
            districtId: { value: "DIST-GBN-17" },
            targetDeviceTier: { value: "SMARTPHONE_5G_4GB" },
          },
          addEventListener: (ev, fn) => { listeners[`form:${ev}`] = fn; },
        };
      }
      if (id === "cold-boot-kit-sync-btn") {
        return { addEventListener: (ev, fn) => { listeners[`sync:${ev}`] = fn; } };
      }
      if (id === "cold-boot-kit-status") return statusEl;
      return null;
    },
  };

  attachColdBootKitHandlers(docStub, async () => { throw new Error("OFFLINE"); }, storage, base);
  await listeners["form:submit"]({ preventDefault: () => {} });
  assert.equal(JSON.parse(storage.getItem("aasha_cold_boot_kit_queue") || "[]").length, 1);

  const flushed = await flushOfflineColdBootKitQueue(fetch, storage, base);
  assert.equal(flushed.synced, 1);
  assert.equal(JSON.parse(storage.getItem("aasha_cold_boot_kit_queue") || "[]").length, 0);

  console.log("G147_COLD_BOOT_HTTP_PASS", manifest.cold_boot_manifest_sha256.slice(0, 12), listed.manifests.length);
} finally {
  await app.close();
}
