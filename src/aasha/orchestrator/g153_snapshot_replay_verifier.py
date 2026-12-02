"""
G153: Offline Rural Centre Disaster-Recovery Restore & Snapshot Replay Verifier
Replays and verifies gzip-compressed USB/SD-card backup snapshots chained to
G152 snapshot SHA-256 seals and G151 WAL recovery checkpoints.
"""
from __future__ import annotations

import base64
import binascii
import gzip
import hashlib
import json
from typing import Any, Dict


def _seal_replay(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "replay_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _seal_g152_snapshot(
    center_id: str,
    snapshot_id: str,
    recovery_checkpoint_sha256: str,
    raw_bytes: int,
    compressed_bytes: int,
    snapshot_gzip_b64: str,
) -> str:
    body = {
        "ok": True,
        "schema_version": "aasha.usb.backup.snapshot.v1",
        "snapshot_id": snapshot_id,
        "center_id": center_id,
        "recovery_checkpoint_sha256": recovery_checkpoint_sha256,
        "raw_bytes": raw_bytes,
        "compressed_bytes": compressed_bytes,
        "snapshot_gzip_b64": snapshot_gzip_b64,
        "offline_only": True,
        "zero_external_urls": True,
    }
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def replay_and_verify_snapshot(
    center_id: str,
    snapshot_id: str,
    snapshot_gzip_b64: str,
    expected_snapshot_sha256: str,
    recovery_checkpoint_sha256: str,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    sid = str(snapshot_id or "").strip()
    b64 = str(snapshot_gzip_b64 or "").strip()
    exp_sha = str(expected_snapshot_sha256 or "").strip().lower()
    rhash = str(recovery_checkpoint_sha256 or "").strip().lower()

    if not cid or not sid or not b64 or len(exp_sha) != 64 or len(rhash) != 64:
        return {"ok": False, "error": "INVALID_DISASTER_RECOVERY_REPLAY_INPUT"}

    try:
        compressed = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError):
        return {"ok": False, "error": "INVALID_SNAPSHOT_BASE64"}

    if len(compressed) == 0 or len(compressed) > 20_971_520:
        return {"ok": False, "error": "SNAPSHOT_SIZE_OUT_OF_BOUNDS"}

    try:
        raw_bytes_data = gzip.decompress(compressed)
        restored_state = json.loads(raw_bytes_data.decode("utf-8"))
    except Exception:
        return {"ok": False, "error": "CORRUPT_GZIP_OR_JSON_SNAPSHOT"}

    if not isinstance(restored_state, dict) or len(restored_state) == 0:
        return {"ok": False, "error": "EMPTY_RESTORED_STATE"}

    recomputed_g152_sha = _seal_g152_snapshot(
        center_id=cid,
        snapshot_id=sid,
        recovery_checkpoint_sha256=rhash,
        raw_bytes=len(raw_bytes_data),
        compressed_bytes=len(compressed),
        snapshot_gzip_b64=b64,
    )
    if recomputed_g152_sha != exp_sha:
        return {"ok": False, "error": "SNAPSHOT_CHECKSUM_MISMATCH"}

    replay_id = f"DRRPL-{cid}-{sid}"
    student_count = int(restored_state.get("student_count", 0) or 0)
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.disaster.recovery.replay.v1",
        "replay_id": replay_id,
        "center_id": cid,
        "snapshot_id": sid,
        "recovery_checkpoint_sha256": rhash,
        "replayed_keys_count": len(restored_state),
        "restored_student_count": student_count,
        "restored_raw_bytes": len(raw_bytes_data),
        "replay_status": "RESTORED_AND_VERIFIED",
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["replay_sha256"] = _seal_replay(result)
    return result


def verify_replay_receipt(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("replay_sha256"):
        return False
    if _seal_replay(receipt) != receipt["replay_sha256"]:
        return False
    if int(receipt.get("restored_raw_bytes", 0)) <= 0:
        return False
    if int(receipt.get("replayed_keys_count", 0)) <= 0:
        return False
    return True
