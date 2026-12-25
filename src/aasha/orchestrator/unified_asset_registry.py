"""Read-only query helper for the AASHA Unified Asset & Curriculum DB (Phase A).

Shared by `book_to_html_compiler.py` (`REUSE -> COMPOSE -> ADAPT -> GENERATE`)
and the upcoming Phase B Task 4 sim/visual matcher agent.

Offline-safe: returns structured metadata only; never injects external URLs
into student HTML5 artifacts.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_UNIFIED_DB = Path(__file__).resolve().parents[3] / ".local" / "aasha_unified_assets.db"

_TOKEN_RE = re.compile(r"[a-zA-Z0-9]{3,}")


def _to_fts_query(raw_query: str) -> str:
    tokens = []
    seen = set()
    for tok in _TOKEN_RE.findall((raw_query or "").lower()):
        if tok in seen or tok in {"the", "and", "for", "with", "from", "class", "chapter", "ncert"}:
            continue
        seen.add(tok)
        tokens.append(f'"{tok}"*')
        if len(tokens) >= 8:
            break
    return " OR ".join(tokens)


def query_matching_assets(
    query: str,
    *,
    asset_types: Optional[List[str]] = None,
    limit: int = 5,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Return top FTS5-matched assets from the unified DB (empty list if DB absent)."""
    target_db = Path(db_path) if db_path else DEFAULT_UNIFIED_DB
    if not target_db.exists():
        return []

    fts_q = _to_fts_query(query)
    if not fts_q:
        return []

    lim = max(1, min(int(limit), 25))
    params: List[Any] = [fts_q]
    type_clause = ""
    if asset_types:
        placeholders = ",".join("?" for _ in asset_types)
        type_clause = f" AND a.asset_type IN ({placeholders})"
        params.extend(asset_types)
    params.append(lim)

    sql = f"""
        SELECT
            a.asset_id,
            a.asset_type,
            a.category,
            a.title,
            a.local_path,
            a.license_spdx,
            a.decision,
            a.score,
            a.offline_suitability,
            a.source_ref
        FROM unified_assets_fts f
        JOIN unified_assets a ON a.asset_id = f.asset_id
        WHERE unified_assets_fts MATCH ? {type_clause}
        ORDER BY bm25(unified_assets_fts), a.score DESC
        LIMIT ?
    """
    conn = sqlite3.connect(f"file:{target_db}?mode=ro", uri=True)
    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.Error:
        return []
    finally:
        conn.close()

    return [
        {
            "asset_id": r[0],
            "asset_type": r[1],
            "category": r[2],
            "title": r[3],
            "local_path": r[4],
            "license_spdx": r[5],
            "decision": r[6],
            "score": r[7],
            "offline_suitability": r[8],
            "source_ref": r[9],
        }
        for r in rows
    ]
