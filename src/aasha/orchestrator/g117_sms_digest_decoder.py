"""
G117: Offline Teacher/District Solar Voice SMS Digest Decoder & Verifier
Parses <= 160B AASHA solar voice SMS payloads offline, validates bounds,
and seals decoded verification receipts with SHA-256 (0 external URLs).
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict

SMS_PATTERN = re.compile(
    r"^AASHA\|([A-Z0-9-]+)\|C=(\d+)\|L=(\d+)\|AVG=([0-9]+(?:\.[0-9]+)?)%\|(DISTRICT_FLUENCY_GREEN|DISTRICT_FLUENCY_WATCH)$"
)


def _seal_decoded(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "decoded_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def decode_and_verify_solar_voice_sms(sms_payload: str) -> Dict[str, Any]:
    raw = str(sms_payload or "").strip()
    if not raw or len(raw.encode("utf-8")) > 160:
        return {"ok": False, "error": "SMS_PAYLOAD_MISSING_OR_OVERSIZED"}

    m = SMS_PATTERN.match(raw)
    if not m:
        return {"ok": False, "error": "MALFORMED_SOLAR_VOICE_SMS"}

    district_id, centres_s, learners_s, avg_s, tier = m.groups()
    centres = int(centres_s)
    learners = int(learners_s)
    avg_score = round(float(avg_s), 1)
    if centres <= 0 or learners <= 0 or avg_score < 0 or avg_score > 100:
        return {"ok": False, "error": "SMS_METRICS_OUT_OF_BOUNDS"}

    expected_tier = "DISTRICT_FLUENCY_GREEN" if avg_score >= 80.0 else "DISTRICT_FLUENCY_WATCH"
    tier_consistent = tier == expected_tier

    receipt: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.solar.sms.decoded.v1",
        "verification_id": f"SDEC-{district_id}-{centres}C-{learners}L",
        "district_id": district_id,
        "centre_count": centres,
        "total_learners": learners,
        "district_avg_score_pct": avg_score,
        "fluency_tier": tier,
        "tier_consistent": tier_consistent,
        "sms_payload_bytes": len(raw.encode("utf-8")),
        "offline_only": True,
        "zero_external_urls": True,
    }
    receipt["decoded_sha256"] = _seal_decoded(receipt)
    return receipt


def verify_decoded_sms_digest(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("decoded_sha256"):
        return False
    return _seal_decoded(receipt) == receipt["decoded_sha256"]
