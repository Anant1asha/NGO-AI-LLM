"""
G116: Offline Solar Centre Voice Bandwidth Digest
Compresses multi-centre voice fluency metrics into a deterministic, zero-URL
SMS/QR-ready digest (<= 160 ASCII bytes) with SHA-256 integrity verification.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _seal_digest(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "voice_digest_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_solar_centre_voice_digest(
    district_id: str,
    centre_rollups: List[Dict[str, Any]],
) -> Dict[str, Any]:
    did = str(district_id or "").strip()
    if not did:
        return {"ok": False, "error": "DISTRICT_ID_REQUIRED"}
    if not centre_rollups:
        return {"ok": False, "error": "CENTRE_ROLLUPS_REQUIRED"}

    total_learners = 0
    weighted_sum = 0.0
    centre_codes: List[str] = []
    for row in centre_rollups:
        cid = str(row.get("center_id") or "").strip().upper()
        learners = int(row.get("learner_count", 0))
        avg_score = float(row.get("avg_score_pct", 0.0))
        if not cid or learners <= 0 or avg_score < 0 or avg_score > 100:
            return {"ok": False, "error": "INVALID_CENTRE_ROLLUP_ROW"}
        centre_codes.append(cid)
        total_learners += learners
        weighted_sum += learners * avg_score

    district_avg = round(weighted_sum / total_learners, 1)
    tier = "DISTRICT_FLUENCY_GREEN" if district_avg >= 80.0 else "DISTRICT_FLUENCY_WATCH"
    digest_id = f"SVDG-{did.upper()}-{len(centre_codes)}C"
    sms_payload = f"AASHA|{did.upper()}|C={len(centre_codes)}|L={total_learners}|AVG={district_avg}%|{tier}"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.solar.voice.digest.v1",
        "digest_id": digest_id,
        "district_id": did,
        "centre_count": len(centre_codes),
        "centre_ids": centre_codes,
        "total_learners": total_learners,
        "district_avg_score_pct": district_avg,
        "fluency_tier": tier,
        "sms_payload": sms_payload,
        "sms_payload_bytes": len(sms_payload.encode("utf-8")),
        "within_sms_160b": len(sms_payload.encode("utf-8")) <= 160,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["voice_digest_sha256"] = _seal_digest(result)
    return result


def verify_solar_centre_voice_digest(digest: Dict[str, Any]) -> bool:
    if not digest.get("ok") or not digest.get("voice_digest_sha256"):
        return False
    return _seal_digest(digest) == digest["voice_digest_sha256"]
