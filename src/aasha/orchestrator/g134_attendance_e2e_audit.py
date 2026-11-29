"""
G134: Attendance Check-In, Streak Seva XP & Parent Digest E2E Audit Certifier
Chains G131 (daily_attendance_qr_checkins), G132 (attendance_streak_seva_awards),
and G133 (parent_attendance_streak_digests) into a cryptographically sealed
offline E2E certification record.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_e2e(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "e2e_attendance_audit_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def certify_attendance_seva_parent_e2e(
    student_id: str,
    center_id: str,
    checkin_sha256: str,
    streak_award_sha256: str,
    attendance_digest_sha256: str,
    streak_days: int,
    seva_xp_awarded: int,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip().upper()
    cid = str(center_id or "").strip().upper()
    c_hash = str(checkin_sha256 or "").strip().lower()
    s_hash = str(streak_award_sha256 or "").strip().lower()
    d_hash = str(attendance_digest_sha256 or "").strip().lower()
    days = int(streak_days)
    xp = int(seva_xp_awarded)

    if (
        not sid
        or not cid
        or len(c_hash) != 64
        or len(s_hash) != 64
        or len(d_hash) != 64
        or days <= 0
        or xp < 0
    ):
        return {"ok": False, "error": "INVALID_ATTENDANCE_E2E_INPUT"}

    cert_id = f"AE2E-{cid}-{sid}-{days}D"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.attendance.e2e.cert.v1",
        "cert_id": cert_id,
        "student_id": sid,
        "center_id": cid,
        "checkin_sha256": c_hash,
        "streak_award_sha256": s_hash,
        "attendance_digest_sha256": d_hash,
        "streak_days": days,
        "seva_xp_awarded": xp,
        "chained_stages": ["G131", "G132", "G133", "G134"],
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["e2e_attendance_audit_sha256"] = _seal_e2e(result)
    return result


def verify_attendance_e2e_certification(cert: Dict[str, Any]) -> bool:
    if not cert.get("ok") or not cert.get("e2e_attendance_audit_sha256"):
        return False
    return _seal_e2e(cert) == cert["e2e_attendance_audit_sha256"]
