"""
G107: Offline Teacher-to-Parent Remediation Closure Digest QR
Generates a bilingual (Hindi + English) offline parent remediation closure
digest QR payload linking cohort closure (G106) to parent visibility with
SHA-256 verification and zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _sign_digest(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "digest_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_parent_remediation_digest_qr(
    student_id: str,
    center_id: str,
    closure_id: str,
    chapter_id: str,
    clearance_rate_pct: float,
    closure_status: str = "COHORT_CLOSED_MASTERED",
) -> Dict[str, Any]:
    sid = str(student_id or "").strip()
    cid = str(center_id or "").strip()
    clid = str(closure_id or "").strip()
    chid = str(chapter_id or "").strip()
    if not sid or not cid or not clid or not chid:
        return {"ok": False, "error": "STUDENT_CENTER_CLOSURE_AND_CHAPTER_REQUIRED"}

    rate = float(clearance_rate_pct)
    if rate < 0 or rate > 100:
        return {"ok": False, "error": "CLEARANCE_RATE_OUT_OF_BOUNDS"}

    digest_id = f"PDIG-{sid.upper()}-{clid.upper()}"
    digest: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.parent.remediation.digest.v1",
        "digest_id": digest_id,
        "student_id": sid,
        "center_id": cid,
        "closure_id": clid,
        "chapter_id": chid,
        "clearance_rate_pct": round(rate, 1),
        "closure_status": str(closure_status or "COHORT_CLOSED_MASTERED").strip(),
        "bilingual_summary_hi": f"अध्याय {chid} में उपचारात्मक दक्षता {round(rate, 1)}% पूर्ण।",
        "bilingual_summary_en": f"Remediation mastery for {chid} reached {round(rate, 1)}%.",
        "offline_only": True,
        "zero_external_urls": True,
    }
    digest["digest_sha256"] = _sign_digest(digest)
    return digest


def verify_parent_remediation_digest_qr(digest: Dict[str, Any]) -> bool:
    if not digest.get("ok") or not digest.get("digest_sha256"):
        return False
    return _sign_digest(digest) == digest["digest_sha256"]
