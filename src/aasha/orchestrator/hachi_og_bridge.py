"""
AASHA <-> OpenGigantic/hachi (.og ObjectGraph) Bridge
Integrates hachi's og_engine parser from packages/hachi/src or
vendor_cache/hachi/hachi-main/src for compact routing-index loading and
on-demand node retrieval.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List

_REPO_ROOT = Path(__file__).resolve().parents[3]
for _hachi_src in (
    _REPO_ROOT / "packages" / "hachi" / "src",
    _REPO_ROOT / "vendor_cache" / "hachi" / "hachi-main" / "src",
):
    if _hachi_src.exists() and str(_hachi_src) not in sys.path:
        sys.path.insert(0, str(_hachi_src))

from hachi.og_engine.parser import parse_og_file  # type: ignore  # noqa: E402


def load_og_skill_index(og_path: str | Path) -> Dict[str, Any]:
    path_str = str(Path(og_path))
    doc = parse_og_file(path_str)
    node_ids: List[str] = [str(getattr(n, "name", "")) for n in (doc.nodes or [])]
    return {
        "ok": True,
        "source_file": doc.source_file,
        "node_count": len(node_ids),
        "node_ids": node_ids,
        "index_prompt": doc.get_index_prompt(),
        "changelog_count": len(doc.changelog or []),
    }


def get_og_node_detail(og_path: str | Path, node_id: str) -> Dict[str, Any]:
    path_str = str(Path(og_path))
    doc = parse_og_file(path_str)
    node = doc.get_node_by_id(str(node_id).strip())
    if node is None:
        return {"ok": False, "error": "OG_NODE_NOT_FOUND", "node_id": node_id}
    return {
        "ok": True,
        "id": getattr(node, "name", node_id),
        "role": getattr(node, "role", None),
        "scope": getattr(node, "scope", None),
        "dense": getattr(node, "dense", None),
        "full": getattr(node, "full", None),
        "assertions": getattr(node, "assertions", []),
    }
