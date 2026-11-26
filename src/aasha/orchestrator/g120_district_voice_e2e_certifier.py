"""
G120: Offline Solar Voice District Full End-to-End Certifier
Chains G116 (SMS Digest) -> G117 (SMS Decoder) -> G118 (Teacher Intervention)
-> G119 (District Closure) and seals the full district voice loop with SHA-256.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from src.aasha.orchestrator.g116_solar_centre_voice_digest import (
    build_solar_centre_voice_digest,
)
from src.aasha.orchestrator.g117_sms_digest_decoder import (
    decode_and_verify_solar_voice_sms,
)
from src.aasha.orchestrator.g118_teacher_intervention_dispatch import (
    build_teacher_intervention_dispatch,
)
from src.aasha.orchestrator.g119_district_intervention_closure import (
    evaluate_district_intervention_closure,
)


def _seal_cert(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "district_e2e_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def run_district_voice_e2e_certification(
    district_id: str,
    target_node_id: str,
    centre_rollups: List[Dict[str, Any]],
    post_avg_score_pct: float,
) -> Dict[str, Any]:
    did = str(district_id or "").strip().upper()
    nid = str(target_node_id or "").strip().upper()
    if not did or not nid or not centre_rollups:
        return {"ok": False, "error": "DISTRICT_NODE_AND_ROLLUPS_REQUIRED"}

    digest = build_solar_centre_voice_digest(district_id=did, centre_rollups=centre_rollups)
    if not digest.get("ok"):
        return {"ok": False, "error": digest.get("error", "G116_DIGEST_FAILED")}

    decoded = decode_and_verify_solar_voice_sms(digest["sms_payload"])
    if not decoded.get("ok"):
        return {"ok": False, "error": decoded.get("error", "G117_DECODE_FAILED")}

    dispatch = build_teacher_intervention_dispatch(
        district_id=did,
        target_node_id=nid,
        district_avg_score_pct=decoded["district_avg_score_pct"],
        fluency_tier=decoded["fluency_tier"],
    )
    if not dispatch.get("ok"):
        return {"ok": False, "error": dispatch.get("error", "G118_DISPATCH_FAILED")}

    closure = evaluate_district_intervention_closure(
        district_id=did,
        dispatch_id=dispatch["dispatch_id"],
        pre_avg_score_pct=decoded["district_avg_score_pct"],
        post_avg_score_pct=post_avg_score_pct,
    )
    if not closure.get("ok"):
        return {"ok": False, "error": closure.get("error", "G119_CLOSURE_FAILED")}

    cert_id = f"DE2E-{did}-{nid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.district.voice.e2e.v1",
        "cert_id": cert_id,
        "district_id": did,
        "target_node_id": nid,
        "digest_id": digest["digest_id"],
        "verification_id": decoded["verification_id"],
        "dispatch_id": dispatch["dispatch_id"],
        "closure_id": closure["closure_id"],
        "pre_avg_score_pct": closure["pre_avg_score_pct"],
        "post_avg_score_pct": closure["post_avg_score_pct"],
        "delta_pct": closure["delta_pct"],
        "closure_status": closure["closure_status"],
        "stages_verified": ["G116", "G117", "G118", "G119"],
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["district_e2e_sha256"] = _seal_cert(result)
    return result


def verify_district_voice_e2e_certification(cert: Dict[str, Any]) -> bool:
    if not cert.get("ok") or not cert.get("district_e2e_sha256"):
        return False
    return _seal_cert(cert) == cert["district_e2e_sha256"]
