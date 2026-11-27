"""
G124: Offline Parent QR Scanner Verifier
Parses scanned AASHA-VQR celebration payloads offline, validates signature
structure and Elo bounds, and seals family engagement receipts with SHA-256.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict

VQR_PATTERN = re.compile(
    r"^AASHA-VQR\|([A-Z0-9-]+)\|([A-Z0-9-]+)\|([A-Z0-9-]+)\|(\d+)\|([0-9a-f]{12})$"
)


def _seal_receipt(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "receipt_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def parse_and_verify_parent_vqr_payload(
    qr_payload: str,
    expected_badge_sha256: str = "",
) -> Dict[str, Any]:
    raw = str(qr_payload or "").strip()
    m = VQR_PATTERN.match(raw)
    if not m:
        return {"ok": False, "error": "MALFORMED_PARENT_VQR_PAYLOAD"}

    badge_id, student_id, center_id, elo_s, sig12 = m.groups()
    elo = int(elo_s)
    if elo < 400 or elo > 3000:
        return {"ok": False, "error": "VQR_ELO_OUT_OF_BOUNDS"}

    exp = str(expected_badge_sha256 or "").strip().lower()
    if exp and not exp.startswith(sig12):
        return {"ok": False, "error": "VQR_SIGNATURE_MISMATCH"}

    receipt: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.parent.vqr.verified.v1",
        "receipt_id": f"VQRR-{badge_id}",
        "badge_id": badge_id,
        "student_id": student_id,
        "center_id": center_id,
        "elo_score": elo,
        "sig12": sig12,
        "family_verified": True,
        "offline_only": True,
        "zero_external_urls": True,
    }
    receipt["receipt_sha256"] = _seal_receipt(receipt)
    return receipt


def verify_family_engagement_receipt(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("receipt_sha256"):
        return False
    return _seal_receipt(receipt) == receipt["receipt_sha256"]
