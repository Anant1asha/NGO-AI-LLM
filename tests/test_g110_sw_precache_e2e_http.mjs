import assert from "node:assert/strict";
import {
  attachG110SwAuditHandlers,
  buildG110SwAuditSummary,
  renderG110SwAuditCard,
  renderTeacherCohortDashboard,
} from "../Aasha-AI/aasha-student-pwa/src/app.js";
import { buildServer } from "../Aasha-AI/server/server.js";

// 1. Verify interactive PWA card markup
const summary = buildG110SwAuditSummary({ centerId: "CTR-G110-01", studentId: "STU-G110-01", totalRemediationTransactions: 8 });
assert.equal(summary.ok, true);

const cardHtml = renderG110SwAuditCard(summary);
assert.ok(cardHtml.includes("id=\"g110-verify-sw-btn\""));
assert.ok(cardHtml.includes("id=\"g110-sw-audit-status\""));

const dashHtml = renderTeacherCohortDashboard({});
assert.ok(dashHtml.includes("g110-sw-audit-card"));

// 2. Live Fastify HTTP + negative 400 + cross-table SQLite audit + DOM click handler
const app = buildServer();
const base = await app.listen({ port: 0, host: "127.0.0.1" });
try {
  // Negative 400: missing centerId
  const badRes = await fetch(`${base}/api/ecosystem/g110-verify-sw-chain`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ studentId: "STU-G110-01" }),
  });
  assert.equal(badRes.status, 400);

  // Valid verify
  const verRes = await fetch(`${base}/api/ecosystem/g110-verify-sw-chain`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ centerId: "CTR-G110-01", studentId: "STU-G110-01" }),
  });
  assert.equal(verRes.status, 200);
  const verData = await verRes.json();
  assert.equal(verData.chainVerified, true);
  assert.ok(verData.audit_sha256.length > 32);

  // GET cross-table audit
  const auditRes = await fetch(`${base}/api/ecosystem/g110-sw-remediation-audit/CTR-G110-01`);
  assert.equal(auditRes.status, 200);
  const audit = await auditRes.json();
  assert.equal(audit.swAuditReady, true);

  // Interactive DOM button click handler
  const listeners = {};
  const statusEl = { textContent: "" };
  const docStub = {
    getElementById: (id) => {
      if (id === "g110-verify-sw-btn") {
        return {
          dataset: { centerId: "CTR-G110-01", studentId: "STU-G110-01" },
          addEventListener: (ev, fn) => { listeners[`btn:${ev}`] = fn; },
        };
      }
      if (id === "g110-sw-audit-status") return statusEl;
      return null;
    },
  };
  attachG110SwAuditHandlers(docStub, fetch, base);
  await listeners["btn:click"]();
  assert.ok(statusEl.textContent.includes("G110 SW Chain Verified"));

  console.log("G110_SW_AUDIT_HTTP_PASS", verData.audit_sha256.slice(0, 12), audit.totalRemediationTransactions);
} finally {
  await app.close();
}
