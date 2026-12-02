"""
G152: Offline USB/SD-Card Backup Snapshot & Integrity Verifier
Exports and verifies gzip-compressed SQLite + PWA offline-state recovery
snapshots (<= 20 MiB) chained to G151 WAL recovery checkpoints.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
from typing import Any, Dict


def _seal_snapshot(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "snapshot_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_usb_backup_snapshot(
    center_id: str,
    recovery_checkpoint_sha256: str,
    state_payload: Dict[str, Any],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    rhash = str(recovery_checkpoint_sha256 or "").strip().lower()
    if not cid or len(rhash) != 64 or not isinstance(state_payload, dict) or len(state_payload) == 0:
        return {"ok": False, "error": "INVALID_USB_SNAPSHOT_INPUT"}

    raw_bytes_data = json.dumps(state_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    compressed = gzip.compress(raw_bytes_data, compresslevel=6)
    if len(compressed) > 20_971_520:
        return {"ok": False, "error": "SNAPSHOT_EXCEEDS_20_MIB"}

    snapshot_b64 = base64.b64encode(compressed).decode("ascii")
    snapshot_id = f"USBSNP-{cid}-{len(compressed)}B"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.usb.backup.snapshot.v1",
        "snapshot_id": snapshot_id,
        "center_id": cid,
        "recovery_checkpoint_sha256": rhash,
        "raw_bytes": len(raw_bytes_data),
        "compressed_bytes": len(compressed),
        "snapshot_gzip_b64": snapshot_b64,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["snapshot_sha256"] = _seal_snapshot(result)
    return result


def verify_usb_backup_snapshot(snap: Dict[str, Any]) -> bool:
    if not snap.get("ok") or not snap.get("snapshot_sha256"):
        return False
    if _seal_snapshot(snap) != snap["snapshot_sha256"]:
        return False
    try:
        raw = gzip.decompress(base64.b64decode(snap["snapshot_gzip_b64"]))
        decoded = json.loads(raw.decode("utf-8"))
        return isinstance(decoded, dict) and len(decoded) > 0
    except Exception:
        return False
