"""
G130: Offline Weekly SW Cache Ecosystem Full End-to-End Audit
Chains G126 (Weekly SW Manifest Signer) -> G127 (Student SW Cache Verifier)
-> G128 (Cache Repair Delta Dispatch) -> G129 (Cache Repair Confirmation)
and seals the full offline SW cache lifecycle with SHA-256 (0 external URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from src.aasha.orchestrator.g126_weekly_sw_manifest_signer import (
    sign_weekly_sw_precache_manifest,
)
from src.aasha.orchestrator.g127_student_sw_cache_verifier import (
    verify_student_sw_cache_readiness,
)
from src.aasha.orchestrator.g128_cache_repair_delta_dispatch import (
    build_cache_repair_delta_dispatch,
)
from src.aasha.orchestrator.g129_student_cache_repair_confirm import (
    confirm_student_cache_repair,
)


def _seal_e2e(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "sw_e2e_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def run_weekly_sw_cache_e2e_audit(
    center_id: str,
    week_id: str,
    student_id: str,
    assets: List[Dict[str, Any]],
    initial_cached_count: int = 1,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    wid = str(week_id or "").strip().upper()
    sid = str(student_id or "").strip().upper()
    if not cid or not wid or not sid or not assets:
        return {"ok": False, "error": "CENTER_WEEK_STUDENT_AND_ASSETS_REQUIRED"}

    manifest = sign_weekly_sw_precache_manifest(center_id=cid, week_id=wid, assets=assets)
    if not manifest.get("ok"):
        return {"ok": False, "error": manifest.get("error", "G126_MANIFEST_FAILED")}

    pre_check = verify_student_sw_cache_readiness(
        student_id=sid,
        manifest=manifest,
        cached_asset_count=initial_cached_count,
    )
    if not pre_check.get("ok"):
        return {"ok": False, "error": pre_check.get("error", "G127_PRECHECK_FAILED")}

    delta = build_cache_repair_delta_dispatch(
        center_id=cid,
        student_id=sid,
        manifest_id=manifest["manifest_id"],
        expected_asset_count=manifest["asset_count"],
        cached_asset_count=initial_cached_count,
    )
    if not delta.get("ok"):
        return {"ok": False, "error": delta.get("error", "G128_DELTA_FAILED")}

    confirm = confirm_student_cache_repair(
        student_id=sid,
        dispatch_id=delta["dispatch_id"],
        expected_asset_count=manifest["asset_count"],
        repaired_asset_count=manifest["asset_count"],
    )
    if not confirm.get("ok"):
        return {"ok": False, "error": confirm.get("error", "G129_CONFIRM_FAILED")}

    audit_id = f"SWE2E-{cid}-{wid}-{sid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.sw.cache.e2e.v1",
        "audit_id": audit_id,
        "center_id": cid,
        "week_id": wid,
        "student_id": sid,
        "manifest_id": manifest["manifest_id"],
        "receipt_id": pre_check["receipt_id"],
        "dispatch_id": delta["dispatch_id"],
        "confirmation_id": confirm["confirmation_id"],
        "repair_status": confirm["repair_status"],
        "stages_verified": ["G126", "G127", "G128", "G129"],
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["sw_e2e_sha256"] = _seal_e2e(result)
    return result


def verify_weekly_sw_cache_e2e_audit(audit: Dict[str, Any]) -> bool:
    if not audit.get("ok") or not audit.get("sw_e2e_sha256"):
        return False
    return _seal_e2e(audit) == audit["sw_e2e_sha256"]
