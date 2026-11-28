"""
G131: Offline Teacher Daily Attendance QR Check-In
Records offline QR student attendance check-ins (PRESENT, LATE, EXCUSED)
with deterministic SHA-256 verification and 0 external URLs.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ALLOWED_STATUSES = {"PRESENT", "LATE", "EXCUSED"}


def _seal_checkin(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "checkin_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def record_daily_attendance_qr_checkin(
    center_id: str,
    student_id: str,
    session_date: str,
    attendance_status: str = "PRESENT",
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    sid = str(student_id or "").strip().upper()
    dt = str(session_date or "").strip()
    st = str(attendance_status or "").strip().upper()
    if not cid or not sid or not DATE_RE.match(dt) or st not in ALLOWED_STATUSES:
        return {"ok": False, "error": "INVALID_ATTENDANCE_QR_CHECKIN_INPUT"}

    checkin_id = f"ATTQR-{cid}-{dt}-{sid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.attendance.qr.checkin.v1",
        "checkin_id": checkin_id,
        "center_id": cid,
        "student_id": sid,
        "session_date": dt,
        "attendance_status": st,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["checkin_sha256"] = _seal_checkin(result)
    return result


def verify_daily_attendance_checkin(checkin: Dict[str, Any]) -> bool:
    if not checkin.get("ok") or not checkin.get("checkin_sha256"):
        return False
    return _seal_checkin(checkin) == checkin["checkin_sha256"]
