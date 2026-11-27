"""
G127: Offline Student SW Manifest Cache Verifier
Verifies signed weekly Service Worker precache manifests inside the Student PWA
against local cached asset counts and seals cache-ready receipts with SHA-256.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict

from src.aasha.orchestrator.g126_weekly_sw_manifest_signer import (
    verify_weekly_sw_precache_manifest,
)


def _seal_receipt(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "cache_receipt_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def verify_student_sw_cache_readiness(
    student_id: str,
    manifest: Dict[str, Any],
    cached_asset_count: int,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip().upper()
    cached = int(cached_asset_count)
    if not sid or cached < 0:
        return {"ok": False, "error": "INVALID_STUDENT_OR_CACHED_COUNT"}
    if not verify_weekly_sw_precache_manifest(manifest):
        return {"ok": False, "error": "INVALID_OR_TAMPERED_SW_MANIFEST"}

    expected_assets = int(manifest["asset_count"])
    cache_ready = cached >= expected_assets
    cache_status = "CACHE_READY_OFFLINE" if cache_ready else "CACHE_REPAIR_REQUIRED"
    receipt_id = f"SWCR-{sid}-{manifest['manifest_id']}"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.student.sw.cache.v1",
        "receipt_id": receipt_id,
        "student_id": sid,
        "manifest_id": manifest["manifest_id"],
        "expected_asset_count": expected_assets,
        "cached_asset_count": cached,
        "cache_ready": cache_ready,
        "cache_status": cache_status,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["cache_receipt_sha256"] = _seal_receipt(result)
    return result


def verify_sw_cache_ready_receipt(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("cache_receipt_sha256"):
        return False
    return _seal_receipt(receipt) == receipt["cache_receipt_sha256"]
