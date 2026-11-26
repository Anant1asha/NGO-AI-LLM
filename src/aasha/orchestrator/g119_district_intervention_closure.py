"""
G119: Offline District Intervention Closure Audit
Compares pre-intervention WATCH score vs post-remediation district fluency
score, computes recovery delta, and seals closure with SHA-256 (0 URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_closure(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "closure_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def evaluate_district_intervention_closure(
    district_id: str,
    dispatch_id: str,
    pre_avg_score_pct: float,
    post_avg_score_pct: float,
) -> Dict[str, Any]:
    did = str(district_id or "").strip().upper()
    dsp = str(dispatch_id or "").strip().upper()
    if not did or not dsp:
        return {"ok": False, "error": "DISTRICT_AND_DISPATCH_REQUIRED"}

    pre = round(float(pre_avg_score_pct), 1)
    post = round(float(post_avg_score_pct), 1)
    if pre < 0 or pre > 100 or post < 0 or post > 100:
        return {"ok": False, "error": "SCORE_OUT_OF_BOUNDS"}

    delta_pct = round(post - pre, 1)
    closure_status = (
        "CLOSURE_VERIFIED_RECOVERY"
        if post >= 80.0 and delta_pct > 0
        else "FOLLOW_UP_NEEDED"
    )
    closure_id = f"DCLS-{did}-{dsp}"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.district.intervention.closure.v1",
        "closure_id": closure_id,
        "district_id": did,
        "dispatch_id": dsp,
        "pre_avg_score_pct": pre,
        "post_avg_score_pct": post,
        "delta_pct": delta_pct,
        "closure_status": closure_status,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["closure_sha256"] = _seal_closure(result)
    return result


def verify_district_intervention_closure(closure: Dict[str, Any]) -> bool:
    if not closure.get("ok") or not closure.get("closure_sha256"):
        return False
    return _seal_closure(closure) == closure["closure_sha256"]
