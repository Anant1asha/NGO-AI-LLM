"""
G132: Offline Student Attendance Streak Seva XP
Awards automatic offline Seva XP streak bonuses to students maintaining
consecutive daily QR attendance check-ins, sealed with SHA-256 (0 URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_streak(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "streak_award_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def award_attendance_streak_seva_xp(
    center_id: str,
    student_id: str,
    streak_days: int,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    sid = str(student_id or "").strip().upper()
    days = int(streak_days)
    if not cid or not sid or days <= 0 or days > 365:
        return {"ok": False, "error": "INVALID_ATTENDANCE_STREAK_INPUT"}

    seva_xp = min(150, days * 15)
    streak_tier = "ATTENDANCE_STREAK_GOLD" if days >= 7 else "ATTENDANCE_STREAK_ACTIVE"
    award_id = f"AXP-{cid}-{sid}-{days}D"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.attendance.streak.xp.v1",
        "award_id": award_id,
        "center_id": cid,
        "student_id": sid,
        "streak_days": days,
        "seva_xp_awarded": seva_xp,
        "streak_tier": streak_tier,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["streak_award_sha256"] = _seal_streak(result)
    return result


def verify_attendance_streak_seva_xp(award: Dict[str, Any]) -> bool:
    if not award.get("ok") or not award.get("streak_award_sha256"):
        return False
    return _seal_streak(award) == award["streak_award_sha256"]
