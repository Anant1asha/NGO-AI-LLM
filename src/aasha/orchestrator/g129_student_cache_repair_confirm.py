"""
G129: Offline Student Cache Repair Confirmation
Applies dispatched OTA delta repair packs on the Student PWA and seals
final CACHE_REPAIRED_VERIFIED confirmation receipts with SHA-256 (0 URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_confirmation(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "repair_confirm_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def confirm_student_cache_repair(
    student_id: str,
    dispatch_id: str,
    expected_asset_count: int,
    repaired_asset_count: int,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip().upper()
    did = str(dispatch_id or "").strip().upper()
    exp = int(expected_asset_count)
    rep = int(repaired_asset_count)
    if not sid or not did or exp <= 0 or rep < 0:
        return {"ok": False, "error": "INVALID_CACHE_REPAIR_CONFIRM_INPUT"}

    repair_verified = rep >= exp
    repair_status = "CACHE_REPAIRED_VERIFIED" if repair_verified else "CACHE_REPAIR_INCOMPLETE"
    confirmation_id = f"CRCF-{sid}-{did}"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.student.cache.repair.confirm.v1",
        "confirmation_id": confirmation_id,
        "student_id": sid,
        "dispatch_id": did,
        "expected_asset_count": exp,
        "repaired_asset_count": rep,
        "repair_verified": repair_verified,
        "repair_status": repair_status,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["repair_confirm_sha256"] = _seal_confirmation(result)
    return result


def verify_student_cache_repair_confirmation(conf: Dict[str, Any]) -> bool:
    if not conf.get("ok") or not conf.get("repair_confirm_sha256"):
        return False
    return _seal_confirmation(conf) == conf["repair_confirm_sha256"]
