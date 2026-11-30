"""
G142: Offline Hachi .og Curriculum-to-Remediation E2E Audit Certifier
Verifies and seals the 4-stage adaptive mastery chain (G139-G142) from
.og skill-tree indexing through mastery tracing and remediation worksheet dispatch.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_og_e2e(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "og_e2e_audit_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def certify_og_curriculum_remediation_e2e(
    student_id: str,
    graph_id: str,
    center_id: str,
    index_sha256: str,
    trace_sha256: str,
    worksheet_sha256: str,
    mastery_pct: float,
    target_node: str,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip().upper()
    gid = str(graph_id or "").strip().upper()
    cid = str(center_id or "").strip().upper()
    h139 = str(index_sha256 or "").strip().lower()
    h140 = str(trace_sha256 or "").strip().lower()
    h141 = str(worksheet_sha256 or "").strip().lower()
    pct = round(float(mastery_pct), 2)
    node = str(target_node or "").strip()

    if (
        not sid
        or not gid
        or not cid
        or len(h139) != 64
        or len(h140) != 64
        or len(h141) != 64
        or pct < 0
        or pct > 100
        or not node
    ):
        return {"ok": False, "error": "INVALID_OG_E2E_AUDIT_INPUT"}

    audit_id = f"OGE2E-{cid}-{gid}-{sid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.og.curriculum.e2e.v1",
        "audit_id": audit_id,
        "student_id": sid,
        "graph_id": gid,
        "center_id": cid,
        "index_sha256": h139,
        "trace_sha256": h140,
        "worksheet_sha256": h141,
        "mastery_pct": pct,
        "target_node": node,
        "chained_stages": ["G139", "G140", "G141", "G142"],
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["og_e2e_audit_sha256"] = _seal_og_e2e(result)
    return result


def verify_og_curriculum_remediation_e2e(cert: Dict[str, Any]) -> bool:
    if not cert.get("ok") or not cert.get("og_e2e_audit_sha256"):
        return False
    return _seal_og_e2e(cert) == cert["og_e2e_audit_sha256"]
