"""
G154: Multi-Device Rural Classroom Peer-Mesh Snapshot Sync & Conflict-Free Ledger Merger
Performs deterministic monotonic LWW/max-register CRDT merge across offline classroom
tablets, chained to G153 verified disaster-recovery replay receipts.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _seal_merge(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "merge_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def merge_peer_mesh_ledgers(
    center_id: str,
    replay_id: str,
    replay_sha256: str,
    peer_devices: List[Dict[str, Any]],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    rid = str(replay_id or "").strip()
    rsha = str(replay_sha256 or "").strip().lower()

    if not cid or not rid or len(rsha) != 64 or not isinstance(peer_devices, list) or len(peer_devices) == 0:
        return {"ok": False, "error": "INVALID_PEER_MESH_MERGE_INPUT"}

    merged: Dict[str, Dict[str, Any]] = {}
    conflicts_resolved = 0

    for item in peer_devices:
        if not isinstance(item, dict):
            return {"ok": False, "error": "INVALID_PEER_DEVICE_RECORD"}
        did = str(item.get("device_id") or "").strip().upper()
        if not did:
            return {"ok": False, "error": "MISSING_PEER_DEVICE_ID"}
        clock = int(item.get("lamport_clock", -1))
        mastery = float(item.get("mastery_score", -1))
        modules = int(item.get("completed_modules", -1))
        if clock < 0 or modules < 0 or mastery < 0 or mastery > 100:
            return {"ok": False, "error": "INVALID_PEER_DEVICE_METRICS"}

        candidate = {
            "device_id": did,
            "lamport_clock": clock,
            "completed_modules": modules,
            "mastery_score": round(mastery, 2),
        }
        if did in merged:
            conflicts_resolved += 1
            prev = merged[did]
            prev_key = (prev["lamport_clock"], prev["completed_modules"], prev["mastery_score"])
            cand_key = (candidate["lamport_clock"], candidate["completed_modules"], candidate["mastery_score"])
            if cand_key > prev_key:
                merged[did] = candidate
        else:
            merged[did] = candidate

    ordered_devices = [merged[k] for k in sorted(merged.keys())]
    max_clock = max(d["lamport_clock"] for d in ordered_devices)
    total_modules = sum(d["completed_modules"] for d in ordered_devices)
    mean_mastery = round(sum(d["mastery_score"] for d in ordered_devices) / len(ordered_devices), 2)
    merge_id = f"PMM-{cid}-{len(ordered_devices)}D-C{max_clock}"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.peer.mesh.merge.v1",
        "merge_id": merge_id,
        "center_id": cid,
        "replay_id": rid,
        "replay_sha256": rsha,
        "merged_device_count": len(ordered_devices),
        "conflicts_resolved": conflicts_resolved,
        "max_lamport_clock": max_clock,
        "total_completed_modules": total_modules,
        "mean_mastery_score": mean_mastery,
        "merged_devices": ordered_devices,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["merge_sha256"] = _seal_merge(result)
    return result


def verify_peer_mesh_merge(merge_doc: Dict[str, Any]) -> bool:
    if not merge_doc.get("ok") or not merge_doc.get("merge_sha256"):
        return False
    if _seal_merge(merge_doc) != merge_doc["merge_sha256"]:
        return False
    if int(merge_doc.get("merged_device_count", 0)) <= 0:
        return False
    return True
