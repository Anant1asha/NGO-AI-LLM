"""
G133: Offline Parent Attendance Streak Digest Card
Generates bilingual (Hindi + English) offline parent celebration & attendance
streak digest cards backed by G131-G132 records with SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_digest(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "attendance_digest_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_parent_attendance_streak_digest(
    student_id: str,
    center_id: str,
    streak_days: int,
    seva_xp_awarded: int,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip().upper()
    cid = str(center_id or "").strip().upper()
    days = int(streak_days)
    xp = int(seva_xp_awarded)
    if not sid or not cid or days <= 0 or xp < 0:
        return {"ok": False, "error": "INVALID_PARENT_ATTENDANCE_DIGEST_INPUT"}

    digest_id = f"PATD-{cid}-{sid}-{days}D"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.parent.attendance.digest.v1",
        "digest_id": digest_id,
        "student_id": sid,
        "center_id": cid,
        "streak_days": days,
        "seva_xp_awarded": xp,
        "message_hi": f"शाबाश! {sid} ने {cid} में लगातार {days} दिन उपस्थिति दर्ज की और {xp} सेवा XP अर्जित किए।",
        "message_en": f"Well done! {sid} achieved a {days}-day attendance streak at {cid} (+{xp} Seva XP).",
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["attendance_digest_sha256"] = _seal_digest(result)
    return result


def verify_parent_attendance_digest(digest: Dict[str, Any]) -> bool:
    if not digest.get("ok") or not digest.get("attendance_digest_sha256"):
        return False
    return _seal_digest(digest) == digest["attendance_digest_sha256"]
