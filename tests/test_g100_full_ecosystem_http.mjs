import assert from "node:assert/strict";
import {
  attachG100EcosystemHandlers,
  buildG100EcosystemAuditSummary,
  renderG100EcosystemAuditCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildG100EcosystemAuditSummary({ centerId: "CTR-G100-01", totalTransactions: 12 });
assert.equal(summary.ok, true);

const cardHtml = renderG100EcosystemAuditCard(summary);
assert.ok(cardHtml.includes("id=\"g100-run-audit-btn\""));
assert.ok(cardHtml.includes("id=\"g100-ecosystem-audit-status\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("g100-ecosystem-audit-card"));

// 2. Live Fastify HTTP + negative 400 + cross-table SQLite audit + DOM click handler
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing centerId
  const badRes = await fetch(`${base}/api/ecosystem/g100-run-e2e-check`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ chapterId: "SCI_CH08" }),
  });
  assert.equal(badRes.status, 400);

  // Valid E2E check
  const runRes = await fetch(`${base}/api/ecosystem/g100-run-e2e-check`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G100-01", chapterId: "SCI_CH08" }),
  });
  assert.equal(runRes.status, 200);
  const runData = await runRes.json();
  assert.equal(runData.status, "ok");
  assert.equal(runData.allStagesVerified, true);
  assert.ok(runData.audit_sha256.length > 32);

  // GET cross-table audit
  const auditRes = await fetch(`${base}/api/ecosystem/g100-centre-to-parent-audit/CTR-G100-01`);
  assert.equal(auditRes.status, 200);
  const audit = await auditRes.json();
  assert.equal(audit.status, "ok");
  assert.equal(audit.offlineOnly, true);

  // Interactive DOM button click handler
  const listeners = {};
  const statusEl = { textContent: "" };
  const docStub = {
    getElementById: (id) => {
      if (id === "g100-run-audit-btn") {
        return {
          dataset: { centerId: "CTR-G100-01", chapterId: "SCI_CH08" },
          addEventListener: (ev, fn) => { listeners[`btn:${ev}`] = fn; },
        };
      }
      if (id === "g100-ecosystem-audit-status") return statusEl;
      return null;
    },
  };
  attachG100EcosystemHandlers(docStub, fetch, base);
  await listeners["btn:click"]();
  assert.ok(statusEl.textContent.includes("G100 Audit Verified"));

  console.log("G100_ECOSYSTEM_E2E_HTTP_PASS", runData.audit_sha256.slice(0, 12), audit.totalTransactions);
} finally {
  await app.close();
}
