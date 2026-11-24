"""
G106: Offline Teacher Cohort Remediation Mastery Closure
Aggregates student remediation completions for an exported remediation pack,
computes cohort mastery clearance rate, determines closure vs follow-up status,
and signs a SHA-256 closure receipt with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _sign_closure(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "closure_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def evaluate_cohort_remediation_closure(
    export_id: str,
    center_id: str,
    completions: List[Dict[str, Any]],
    min_clearance_pct: float = 75.0,
) -> Dict[str, Any]:
    eid = str(export_id or "").strip()
    cid = str(center_id or "").strip()
    if not eid or not cid:
        return {"ok": False, "error": "EXPORT_AND_CENTER_REQUIRED"}
    if not completions:
        return {"ok": False, "error": "COMPLETIONS_REQUIRED"}

    threshold = float(min_clearance_pct)
    if threshold < 0 or threshold > 100:
        return {"ok": False, "error": "INVALID_CLEARANCE_THRESHOLD"}

    total = len(completions)
    cleared = sum(1 for c in completions if bool(c.get("mastery_cleared")))
    clearance_rate_pct = round((cleared / total) * 100.0, 1)
    closure_status = "COHORT_CLOSED_MASTERED" if clearance_rate_pct >= threshold else "FOLLOWUP_REQUIRED"

    closure_id = f"CLOSE-{cid.upper()}-{eid.upper()}"
    receipt: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.teacher.cohort.closure.v1",
        "closure_id": closure_id,
        "export_id": eid,
        "center_id": cid,
        "total_completions": total,
        "cleared_count": cleared,
        "clearance_rate_pct": clearance_rate_pct,
        "min_clearance_pct": round(threshold, 1),
        "closure_status": closure_status,
        "offline_only": True,
        "zero_external_urls": True,
    }
    receipt["closure_sha256"] = _sign_closure(receipt)
    return receipt


def verify_cohort_remediation_closure(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("closure_sha256"):
        return False
    return _sign_closure(receipt) == receipt["closure_sha256"]
