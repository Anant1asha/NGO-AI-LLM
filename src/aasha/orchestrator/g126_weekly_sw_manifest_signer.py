"""
G126: Offline Teacher Weekly Service Worker Precache Manifest Signer
Signs weekly offline Service Worker precache manifests for zero-connectivity
solar centres, enforcing <= 20 MiB per asset and 0 external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

MAX_CHILD_HTML_BYTES = 20_971_520


def _seal_manifest(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "manifest_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def sign_weekly_sw_precache_manifest(
    center_id: str,
    week_id: str,
    assets: List[Dict[str, Any]],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    wid = str(week_id or "").strip().upper()
    if not cid or not wid:
        return {"ok": False, "error": "CENTER_AND_WEEK_REQUIRED"}
    if not assets:
        return {"ok": False, "error": "ASSETS_REQUIRED"}

    normalized: List[Dict[str, Any]] = []
    total_bytes = 0
    for asset in assets:
        path = str(asset.get("path") or "").strip()
        size_bytes = int(asset.get("size_bytes", 0))
        if not path or "http://" in path.lower() or "https://" in path.lower():
            return {"ok": False, "error": "EXTERNAL_URL_OR_EMPTY_PATH_FORBIDDEN"}
        if size_bytes <= 0 or size_bytes > MAX_CHILD_HTML_BYTES:
            return {"ok": False, "error": "ASSET_EXCEEDS_20_MIB_CAP"}
        total_bytes += size_bytes
        normalized.append({"path": path, "size_bytes": size_bytes})

    manifest_id = f"SWMF-{cid}-{wid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.sw.weekly.manifest.v1",
        "manifest_id": manifest_id,
        "center_id": cid,
        "week_id": wid,
        "asset_count": len(normalized),
        "total_bytes": total_bytes,
        "assets": normalized,
        "within_20_mib_per_asset": True,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["manifest_sha256"] = _seal_manifest(result)
    return result


def verify_weekly_sw_precache_manifest(manifest: Dict[str, Any]) -> bool:
    if not manifest.get("ok") or not manifest.get("manifest_sha256"):
        return False
    return _seal_manifest(manifest) == manifest["manifest_sha256"]
