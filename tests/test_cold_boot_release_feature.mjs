import assert from "node:assert/strict";
import * as appMod from "../Aasha-AI/aasha-student-pwa/src/app.js";
import * as cbMod from "../Aasha-AI/aasha-student-pwa/src/features/cold_boot_release.js";

const expectedExports = [
  "buildSolarP2PSyncE2ESummary",
  "renderSolarP2PSyncE2ECard",
  "flushOfflineSolarP2PSyncE2EQueue",
  "attachSolarP2PSyncE2EHandlers",
  "buildMvpReleaseGateSummary",
  "renderMvpReleaseGateCard",
  "flushOfflineMvpReleaseGateQueue",
  "attachMvpReleaseGateHandlers",
  "buildColdBootKitSummary",
  "renderColdBootKitCard",
  "flushOfflineColdBootKitQueue",
  "attachColdBootKitHandlers",
  "buildColdBootSelfCheckSummary",
  "renderColdBootSelfCheckCard",
  "flushOfflineColdBootSelfCheckQueue",
  "attachColdBootSelfCheckHandlers",
];

for (const sym of expectedExports) {
  assert.ok(sym in cbMod, `cold_boot_release.js missing export: ${sym}`);
  assert.equal(appMod[sym], cbMod[sym], `app.js re-export mismatch for ${sym}`);
}

assert.ok(cbMod.renderSolarP2PSyncE2ECard({ centerId: "ctr-15" }).includes("CTR-15"));
assert.ok(cbMod.renderMvpReleaseGateCard({ districtId: "dist-20" }).includes("DIST-20"));
assert.ok(cbMod.renderColdBootKitCard({ centerId: "ctr-kit" }).includes("CTR-KIT"));
assert.ok(cbMod.renderColdBootSelfCheckCard({ kitId: "KIT-99" }).includes("KIT-99"));

function makeStorage(initial) {
  const store = new Map(Object.entries(initial));
  return {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
  };
}

let calls = 0;
const mockFetch = async () => {
  calls += 1;
  return { ok: calls % 2 === 1 };
};

const storage = makeStorage({
  aasha_solar_p2p_e2e_queue: JSON.stringify([
    { endpoint: "/api/solar/p2p-sync-e2e-certify", payload: { id: 1 } },
    { endpoint: "/api/solar/p2p-sync-e2e-certify", payload: { id: 2 } },
  ]),
  aasha_mvp_release_gate_queue: JSON.stringify([
    { endpoint: "/api/release/dec-2026-mvp-gate", payload: { id: 1 } },
  ]),
  aasha_cold_boot_kit_queue: JSON.stringify([
    { endpoint: "/api/center/cold-boot-kit", payload: { id: 1 } },
  ]),
  aasha_cold_boot_self_check_queue: JSON.stringify([
    { endpoint: "/api/center/cold-boot-self-check", payload: { id: 1 } },
  ]),
});

assert.deepEqual(await cbMod.flushOfflineSolarP2PSyncE2EQueue(mockFetch, storage, ""), { synced: 1, remaining: 1 });
assert.deepEqual(await cbMod.flushOfflineMvpReleaseGateQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });
assert.deepEqual(await cbMod.flushOfflineColdBootKitQueue(mockFetch, storage, ""), { synced: 0, remaining: 1 });
assert.deepEqual(await cbMod.flushOfflineColdBootSelfCheckQueue(mockFetch, storage, ""), { synced: 1, remaining: 0 });

console.log("✅ Cold-Boot & MVP Release Gate Feature Module & Offline Flush Test PASSED (16/16 exports verified).");
