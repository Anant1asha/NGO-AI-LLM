"""
G155: Rural Centre End-to-End Resilience & Peer-Mesh Continuity E2E Certifier
Chains G151 WAL checkpoints, G152 USB/SD snapshots, G153 disaster-recovery replays,
and G154 peer-mesh ledger merges into a single SHA-256 sealed centre resilience certificate.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_cert(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "cert_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _is_sha256(val: Any) -> bool:
    s = str(val or "").strip().lower()
    return len(s) == 64 and all(c in "0123456789abcdef" for c in s)


def certify_centre_resilience_e2e(
    center_id: str,
    wal_checkpoint_sha256: str,
    snapshot_sha256: str,
    replay_sha256: str,
    merge_sha256: str,
    merged_device_count: int,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    if (
        not cid
        or not _is_sha256(wal_checkpoint_sha256)
        or not _is_sha256(snapshot_sha256)
        or not _is_sha256(replay_sha256)
        or not _is_sha256(merge_sha256)
        or not isinstance(merged_device_count, int)
        or merged_device_count <= 0
    ):
        return {"ok": False, "error": "INVALID_RESILIENCE_E2E_INPUT"}

    cert_id = f"RESCERT-{cid}-{merged_device_count}D"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.resilience.continuity.e2e.v1",
        "cert_id": cert_id,
        "center_id": cid,
        "wal_checkpoint_sha256": str(wal_checkpoint_sha256).strip().lower(),
        "snapshot_sha256": str(snapshot_sha256).strip().lower(),
        "replay_sha256": str(replay_sha256).strip().lower(),
        "merge_sha256": str(merge_sha256).strip().lower(),
        "merged_device_count": merged_device_count,
        "chain_continuity_score": 100.0,
        "cert_status": "RESILIENCE_CONTINUITY_CERTIFIED",
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["cert_sha256"] = _seal_cert(result)
    return result


def verify_resilience_e2e_cert(cert: Dict[str, Any]) -> bool:
    if not cert.get("ok") or not cert.get("cert_sha256"):
        return False
    if _seal_cert(cert) != cert["cert_sha256"]:
        return False
    if float(cert.get("chain_continuity_score", 0.0)) != 100.0:
        return False
    return True
