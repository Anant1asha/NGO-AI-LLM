"""
G135: Offline Centre Attendance & Seva Cohort CSV/JSON Export
Aggregates certified G131-G134 attendance-seva-parent E2E records into
an offline-ready CSV + JSON cohort export with SHA-256 verification.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from typing import Any, Dict, List


def _seal_export(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "export_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_centre_attendance_cohort_export(
    center_id: str,
    records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    if not cid or not isinstance(records, list) or len(records) == 0:
        return {"ok": False, "error": "INVALID_CENTRE_EXPORT_INPUT"}

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "cert_id",
        "student_id",
        "center_id",
        "streak_days",
        "seva_xp_awarded",
        "e2e_attendance_audit_sha256",
    ])

    total_seva_xp = 0
    total_streak_days = 0
    for row in records:
        days = int(row.get("streak_days", row.get("streakDays", 0)))
        xp = int(row.get("seva_xp_awarded", row.get("sevaXpAwarded", 0)))
        total_streak_days += days
        total_seva_xp += xp
        writer.writerow([
            str(row.get("cert_id", row.get("certId", ""))),
            str(row.get("student_id", row.get("studentId", ""))).upper(),
            cid,
            days,
            xp,
            str(row.get("e2e_attendance_audit_sha256", row.get("e2eAttendanceAuditSha256", ""))),
        ])

    record_count = len(records)
    avg_streak_days = round(total_streak_days / record_count, 2)
    export_id = f"CEXP-{cid}-{record_count}R"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.centre.attendance.export.v1",
        "export_id": export_id,
        "center_id": cid,
        "record_count": record_count,
        "total_seva_xp": total_seva_xp,
        "avg_streak_days": avg_streak_days,
        "csv_payload": buf.getvalue(),
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["export_sha256"] = _seal_export(result)
    return result


def verify_centre_attendance_export(export_doc: Dict[str, Any]) -> bool:
    if not export_doc.get("ok") or not export_doc.get("export_sha256"):
        return False
    return _seal_export(export_doc) == export_doc["export_sha256"]
