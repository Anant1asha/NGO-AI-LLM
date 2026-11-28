"""
G128: Offline Centre Cache Repair Delta Dispatch
Generates compressed offline OTA delta repair manifests when student PWA
cache verifications report CACHE_REPAIR_REQUIRED, sealed with SHA-256.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_delta(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "delta_dispatch_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_cache_repair_delta_dispatch(
    center_id: str,
    student_id: str,
    manifest_id: str,
    expected_asset_count: int,
    cached_asset_count: int,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    sid = str(student_id or "").strip().upper()
    mid = str(manifest_id or "").strip().upper()
    exp = int(expected_asset_count)
    cached = int(cached_asset_count)
    if not cid or not sid or not mid or exp <= 0 or cached < 0:
        return {"ok": False, "error": "INVALID_CACHE_REPAIR_DELTA_INPUT"}

    missing_count = max(0, exp - cached)
    repair_mode = "OTA_DELTA_REPAIR_DISPATCHED" if missing_count > 0 else "NO_REPAIR_NEEDED"
    dispatch_id = f"CRDL-{cid}-{sid}-{mid}"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.cache.repair.delta.v1",
        "dispatch_id": dispatch_id,
        "center_id": cid,
        "student_id": sid,
        "manifest_id": mid,
        "expected_asset_count": exp,
        "cached_asset_count": cached,
        "missing_asset_count": missing_count,
        "repair_mode": repair_mode,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["delta_dispatch_sha256"] = _seal_delta(result)
    return result


def verify_cache_repair_delta_dispatch(dispatch: Dict[str, Any]) -> bool:
    if not dispatch.get("ok") or not dispatch.get("delta_dispatch_sha256"):
        return False
    return _seal_delta(dispatch) == dispatch["delta_dispatch_sha256"]
