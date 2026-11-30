"""
G140: Offline Hachi ObjectGraph (.og) Node Assertion & Mastery Tracer
Maps student mastery completions onto indexed .og skill-tree nodes for
adaptive remediation routing with SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _seal_trace(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "trace_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def trace_hachi_og_node_mastery(
    student_id: str,
    graph_id: str,
    mastered_nodes: List[str],
    all_nodes: List[str],
) -> Dict[str, Any]:
    sid = str(student_id or "").strip().upper()
    gid = str(graph_id or "").strip().upper()
    if not sid or not gid or not isinstance(all_nodes, list) or len(all_nodes) == 0:
        return {"ok": False, "error": "INVALID_HACHI_MASTERY_INPUT"}

    mastered_set = {str(n).strip() for n in (mastered_nodes or []) if str(n).strip()}
    clean_all = [str(n).strip() for n in all_nodes if str(n).strip()]
    if not clean_all:
        return {"ok": False, "error": "INVALID_HACHI_MASTERY_INPUT"}

    mastered_in_graph = [n for n in clean_all if n in mastered_set]
    remaining = [n for n in clean_all if n not in mastered_set]
    mastery_pct = round((len(mastered_in_graph) / len(clean_all)) * 100.0, 2)
    next_node = remaining[0] if remaining else "COMPLETED"
    trace_id = f"HOGM-{gid}-{sid}-{len(mastered_in_graph)}OF{len(clean_all)}"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.hachi.og.mastery.trace.v1",
        "trace_id": trace_id,
        "student_id": sid,
        "graph_id": gid,
        "mastered_count": len(mastered_in_graph),
        "total_nodes": len(clean_all),
        "mastery_pct": mastery_pct,
        "next_remediation_node": next_node,
        "remaining_nodes": remaining,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["trace_sha256"] = _seal_trace(result)
    return result


def verify_hachi_og_mastery_trace(trace: Dict[str, Any]) -> bool:
    if not trace.get("ok") or not trace.get("trace_sha256"):
        return False
    return _seal_trace(trace) == trace["trace_sha256"]
