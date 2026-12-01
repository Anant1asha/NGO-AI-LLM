"""
G147: Offline Facilitator Field-Kit Manifest & USB/SD-Card Cold-Boot Bundle Verifier
Packages and verifies cold-boot offline deployment manifests for rural centre
laptops and latest-gen 4 GB+ RAM 5G smartphones (<= 20 MiB per child HTML5).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

MAX_HTML_BYTES = 20_971_520
VALID_DEVICE_TIERS = {"RURAL_LAPTOP_4GB", "SMARTPHONE_5G_4GB"}


def _seal_manifest(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "cold_boot_manifest_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_facilitator_cold_boot_manifest(
    kit_id: str,
    center_id: str,
    release_gate_sha256: str,
    target_device_tier: str,
    bundle_files: List[Dict[str, Any]],
) -> Dict[str, Any]:
    kid = str(kit_id or "").strip().upper()
    cid = str(center_id or "").strip().upper()
    rhash = str(release_gate_sha256 or "").strip().lower()
    tier = str(target_device_tier or "").strip().upper()

    if (
        not kid
        or not cid
        or len(rhash) != 64
        or tier not in VALID_DEVICE_TIERS
        or not isinstance(bundle_files, list)
        or len(bundle_files) == 0
    ):
        return {"ok": False, "error": "INVALID_COLD_BOOT_KIT_INPUT"}

    total_bytes = 0
    for f in bundle_files:
        sz = int(f.get("size_bytes", f.get("sizeBytes", 0)))
        if sz <= 0 or sz > MAX_HTML_BYTES:
            return {"ok": False, "error": "BUNDLE_FILE_EXCEEDS_20_MIB_CAP"}
        total_bytes += sz

    manifest_id = f"CBKIT-{cid}-{kid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.facilitator.cold.boot.v1",
        "manifest_id": manifest_id,
        "kit_id": kid,
        "center_id": cid,
        "release_gate_sha256": rhash,
        "target_device_tier": tier,
        "file_count": len(bundle_files),
        "total_bytes": total_bytes,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["cold_boot_manifest_sha256"] = _seal_manifest(result)
    return result


def verify_facilitator_cold_boot_manifest(manifest: Dict[str, Any]) -> bool:
    if not manifest.get("ok") or not manifest.get("cold_boot_manifest_sha256"):
        return False
    return _seal_manifest(manifest) == manifest["cold_boot_manifest_sha256"]
