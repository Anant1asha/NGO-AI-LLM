"""
G118: Offline Teacher Intervention Action Dispatch
Evaluates decoded district solar SMS fluency tiers and dispatches targeted
offline remediation worksheet plans with SHA-256 verification (0 URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_dispatch(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "intervention_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_teacher_intervention_dispatch(
    district_id: str,
    target_node_id: str,
    district_avg_score_pct: float,
    fluency_tier: str,
) -> Dict[str, Any]:
    did = str(district_id or "").strip().upper()
    nid = str(target_node_id or "").strip().upper()
    tier = str(fluency_tier or "").strip().upper()
    if not did or not nid or tier not in ("DISTRICT_FLUENCY_GREEN", "DISTRICT_FLUENCY_WATCH"):
        return {"ok": False, "error": "INVALID_INTERVENTION_DISPATCH_INPUT"}

    avg = round(float(district_avg_score_pct), 1)
    if avg < 0 or avg > 100:
        return {"ok": False, "error": "SCORE_OUT_OF_BOUNDS"}

    action_mode = (
        "ACTION_REQUIRED_REMEDIATION_WORKSHEET"
        if tier == "DISTRICT_FLUENCY_WATCH" or avg < 80.0
        else "NO_INTERVENTION_MONITOR"
    )
    worksheet_pack_id = f"REM-{did}-{nid}"
    dispatch_id = f"INTV-{did}-{nid}"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.teacher.intervention.v1",
        "dispatch_id": dispatch_id,
        "district_id": did,
        "target_node_id": nid,
        "district_avg_score_pct": avg,
        "fluency_tier": tier,
        "action_mode": action_mode,
        "worksheet_pack_id": worksheet_pack_id,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["intervention_sha256"] = _seal_dispatch(result)
    return result


def verify_teacher_intervention_dispatch(dispatch: Dict[str, Any]) -> bool:
    if not dispatch.get("ok") or not dispatch.get("intervention_sha256"):
        return False
    return _seal_dispatch(dispatch) == dispatch["intervention_sha256"]
