"""
G139: Offline Hachi ObjectGraph (.og) Curriculum Skill-Tree Indexer
Indexes OpenGigantic/hachi .og skill-tree graphs via hachi_og_bridge into
a SHA-256-sealed offline curriculum index for Centre PWA & Student exploration.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

from aasha.orchestrator.hachi_og_bridge import get_og_node_detail, load_og_skill_index


def _seal_index(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "index_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_hachi_skill_tree_index(
    graph_id: str,
    og_path: str | Path,
) -> Dict[str, Any]:
    gid = str(graph_id or "").strip().upper()
    path_obj = Path(og_path) if og_path else None
    if not gid or path_obj is None or not path_obj.exists():
        return {"ok": False, "error": "INVALID_HACHI_OG_INDEX_INPUT"}

    idx = load_og_skill_index(path_obj)
    node_ids: List[str] = list(idx.get("node_ids") or [])
    nodes_summary: List[Dict[str, Any]] = []
    for nid in node_ids:
        detail = get_og_node_detail(path_obj, nid)
        if detail.get("ok"):
            nodes_summary.append({
                "id": detail["id"],
                "role": detail.get("role"),
                "scope": detail.get("scope"),
                "assertion_count": len(detail.get("assertions") or []),
            })

    index_id = f"HOGI-{gid}-{len(node_ids)}N"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.hachi.og.skill.index.v1",
        "index_id": index_id,
        "graph_id": gid,
        "source_file": str(idx.get("source_file", path_obj.name)),
        "node_count": len(node_ids),
        "node_ids": node_ids,
        "nodes_summary": nodes_summary,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["index_sha256"] = _seal_index(result)
    return result


def verify_hachi_skill_tree_index(index_doc: Dict[str, Any]) -> bool:
    if not index_doc.get("ok") or not index_doc.get("index_sha256"):
        return False
    return _seal_index(index_doc) == index_doc["index_sha256"]
