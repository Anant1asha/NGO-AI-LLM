"""
G99: Offline Parent Seva Badge Certificate QR Verifier
Generates and cryptographically verifies bilingual (Hindi + English) offline
Seva & Arena tournament certificates for parents with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Optional


def _sign_certificate(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "certificate_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def issue_parent_seva_certificate_qr(
    student_id: str,
    badge_id: str,
    chapter_id: str,
    badge_tier: str = "GOLD_SEVA_CHAMPION",
    xp_awarded: int = 60,
    center_id: str = "CTR-GN-01",
) -> Dict[str, Any]:
    sid = str(student_id or "").strip()
    bid = str(badge_id or "").strip()
    chid = str(chapter_id or "").strip()
    if not sid or not bid or not chid:
        return {"ok": False, "error": "STUDENT_BADGE_AND_CHAPTER_REQUIRED"}
    xp = int(xp_awarded)
    if xp < 0:
        return {"ok": False, "error": "XP_CANNOT_BE_NEGATIVE"}

    cert_id = f"CERT-{bid.upper()}"
    cert: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.parent.seva.certificate.v1",
        "certificate_id": cert_id,
        "student_id": sid,
        "badge_id": bid,
        "chapter_id": chid,
        "center_id": str(center_id or "CTR-GN-01").strip(),
        "badge_tier": str(badge_tier or "GOLD_SEVA_CHAMPION").strip(),
        "xp_awarded": xp,
        "bilingual_title": "सेवा एवं दक्षता प्रमाणपत्र / Seva & Mastery Certificate",
        "offline_only": True,
        "zero_external_urls": True,
    }
    cert["certificate_sha256"] = _sign_certificate(cert)
    return cert


def verify_parent_seva_certificate_qr(
    cert_payload: Dict[str, Any],
    expected_sha256: Optional[str] = None,
) -> Dict[str, Any]:
    if not cert_payload.get("ok") or not cert_payload.get("certificate_sha256"):
        return {"ok": False, "verified": False, "error": "MISSING_CERTIFICATE_SHA256"}
    computed = _sign_certificate(cert_payload)
    if computed != cert_payload.get("certificate_sha256"):
        return {"ok": False, "verified": False, "error": "CERTIFICATE_SHA256_MISMATCH"}
    if expected_sha256 and computed != expected_sha256:
        return {"ok": False, "verified": False, "error": "EXPECTED_SHA256_MISMATCH"}
    return {
        "ok": True,
        "verified": True,
        "certificate_id": cert_payload.get("certificate_id"),
        "certificate_sha256": computed,
    }
