"""A local-first registry for reusable K-12 datasets and textbook assets.

This module intentionally does not download corpora, run OCR, create embeddings,
or call an LLM. It inventories source manifests, deduplicates by SHA-256, and
plans the cheapest safe next action. Network ingestion is a separate, gated task.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = "1.0.0"
DEFAULT_DB = Path("data/k12_resource_registry.sqlite3")

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS registry_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS resource_sources (
    source_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    provider TEXT NOT NULL,
    source_type TEXT NOT NULL,
    canonical_url TEXT NOT NULL,
    coverage_json TEXT NOT NULL,
    declared_license TEXT NOT NULL,
    rights_status TEXT NOT NULL,
    reuse_policy TEXT NOT NULL,
    notes TEXT NOT NULL,
    source_record_sha256 TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS resource_assets (
    asset_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES resource_sources(source_id),
    external_id TEXT NOT NULL,
    board TEXT NOT NULL DEFAULT '',
    grade TEXT NOT NULL DEFAULT '',
    subject TEXT NOT NULL DEFAULT '',
    medium TEXT NOT NULL DEFAULT '',
    academic_year TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL DEFAULT '',
    license_id TEXT NOT NULL DEFAULT '',
    rights_status TEXT NOT NULL DEFAULT 'unknown',
    sha256 TEXT NOT NULL DEFAULT '',
    local_path TEXT NOT NULL DEFAULT '',
    extracted_text_path TEXT NOT NULL DEFAULT '',
    has_text_layer INTEGER NOT NULL DEFAULT 0,
    extraction_status TEXT NOT NULL DEFAULT 'not_started',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(source_id, external_id)
);
CREATE INDEX IF NOT EXISTS idx_resource_assets_curriculum
    ON resource_assets(board, grade, subject, medium, academic_year);
CREATE INDEX IF NOT EXISTS idx_resource_assets_hash ON resource_assets(sha256);
CREATE TABLE IF NOT EXISTS content_cache (
    sha256 TEXT PRIMARY KEY,
    local_path TEXT NOT NULL DEFAULT '',
    extracted_text_path TEXT NOT NULL DEFAULT '',
    extraction_status TEXT NOT NULL DEFAULT 'not_started',
    has_text_layer INTEGER NOT NULL DEFAULT 0,
    first_seen_source_id TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def init_db(db_path: Path | str = DEFAULT_DB) -> Path:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT INTO registry_meta(key,value) VALUES('schema_version',?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (SCHEMA_VERSION,),
        )
    return path


def _validate_source(source: dict[str, Any]) -> None:
    required = ("source_id", "title", "provider", "source_type", "canonical_url", "declared_license", "rights_status", "reuse_policy")
    missing = [key for key in required if not str(source.get(key, "")).strip()]
    if missing:
        raise ValueError(f"source missing required fields: {', '.join(missing)}")
    if source["rights_status"] not in {"approved", "conditional", "unknown", "blocked"}:
        raise ValueError(f"invalid rights_status for {source['source_id']}")
    if source["reuse_policy"] not in {"metadata_only", "selective_download", "approved_download"}:
        raise ValueError(f"invalid reuse_policy for {source['source_id']}")


def ingest_manifest(manifest: dict[str, Any], db_path: Path | str = DEFAULT_DB) -> dict[str, int]:
    """Upsert source and asset metadata only. No document bytes are downloaded."""
    if manifest.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unsupported manifest schema_version: {manifest.get('schema_version')!r}")
    sources = manifest.get("sources")
    if not isinstance(sources, list):
        raise ValueError("manifest.sources must be a list")
    init_db(db_path)
    source_count = asset_count = 0
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        for source in sources:
            _validate_source(source)
            conn.execute(
                """INSERT INTO resource_sources
                (source_id,title,provider,source_type,canonical_url,coverage_json,declared_license,rights_status,reuse_policy,notes,source_record_sha256)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(source_id) DO UPDATE SET title=excluded.title, provider=excluded.provider,
                source_type=excluded.source_type, canonical_url=excluded.canonical_url,
                coverage_json=excluded.coverage_json, declared_license=excluded.declared_license,
                rights_status=excluded.rights_status, reuse_policy=excluded.reuse_policy,
                notes=excluded.notes, source_record_sha256=excluded.source_record_sha256,
                updated_at=CURRENT_TIMESTAMP""",
                (source["source_id"], source["title"], source["provider"], source["source_type"],
                 source["canonical_url"], _canonical_json(source.get("coverage", {})),
                 source["declared_license"], source["rights_status"], source["reuse_policy"],
                 str(source.get("notes", "")), _digest(source)),
            )
            source_count += 1
            for asset in source.get("assets", []):
                external_id = str(asset.get("external_id", "")).strip()
                if not external_id:
                    raise ValueError(f"asset in {source['source_id']} has no external_id")
                sha = str(asset.get("sha256", "")).lower().strip()
                if sha and (len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha)):
                    raise ValueError(f"invalid SHA-256 for asset {external_id}")
                asset_id = hashlib.sha256(f"{source['source_id']}:{external_id}".encode()).hexdigest()
                values = (asset_id, source["source_id"], external_id, str(asset.get("board", "")),
                          str(asset.get("grade", "")), str(asset.get("subject", "")),
                          str(asset.get("medium", "")), str(asset.get("academic_year", "")),
                          str(asset.get("title", "")), str(asset.get("source_url", "")),
                          str(asset.get("license_id", source["declared_license"])),
                          str(asset.get("rights_status", source["rights_status"])), sha,
                          str(asset.get("local_path", "")), str(asset.get("extracted_text_path", "")),
                          int(bool(asset.get("has_text_layer", False))),
                          str(asset.get("extraction_status", "not_started")),
                          _canonical_json(asset.get("metadata", {})))
                conn.execute(
                    """INSERT INTO resource_assets
                    (asset_id,source_id,external_id,board,grade,subject,medium,academic_year,title,source_url,license_id,rights_status,sha256,local_path,extracted_text_path,has_text_layer,extraction_status,metadata_json)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(source_id,external_id) DO UPDATE SET board=excluded.board,grade=excluded.grade,
                    subject=excluded.subject,medium=excluded.medium,academic_year=excluded.academic_year,
                    title=excluded.title,source_url=excluded.source_url,license_id=excluded.license_id,
                    rights_status=excluded.rights_status,sha256=excluded.sha256,local_path=excluded.local_path,
                    extracted_text_path=excluded.extracted_text_path,has_text_layer=excluded.has_text_layer,
                    extraction_status=excluded.extraction_status,metadata_json=excluded.metadata_json""",
                    values,
                )
                if sha:
                    conn.execute(
                        """INSERT INTO content_cache(sha256,local_path,extracted_text_path,extraction_status,has_text_layer,first_seen_source_id)
                        VALUES(?,?,?,?,?,?) ON CONFLICT(sha256) DO UPDATE SET
                        local_path=CASE WHEN content_cache.local_path='' THEN excluded.local_path ELSE content_cache.local_path END,
                        extracted_text_path=CASE WHEN content_cache.extracted_text_path='' THEN excluded.extracted_text_path ELSE content_cache.extracted_text_path END,
                        has_text_layer=MAX(content_cache.has_text_layer,excluded.has_text_layer)""",
                        (sha, str(asset.get("local_path", "")), str(asset.get("extracted_text_path", "")),
                         str(asset.get("extraction_status", "not_started")), int(bool(asset.get("has_text_layer", False))), source["source_id"]),
                    )
                asset_count += 1
    return {"sources_upserted": source_count, "assets_upserted": asset_count}


def plan_asset_action(asset: dict[str, Any], source: dict[str, Any], cache: dict[str, Any] | None = None,
                      allow_download: bool = False) -> str:
    """Return the cheapest safe action without performing it."""
    rights = str(asset.get("rights_status", source.get("rights_status", "unknown")))
    if rights in {"blocked", "unknown"}:
        return "rights_review_required"
    sha = str(asset.get("sha256", "")).lower()
    cache = cache or {}
    if sha and sha in cache:
        cached = cache[sha]
        text_path = str(cached.get("extracted_text_path", ""))
        local_path = str(cached.get("local_path", ""))
        if text_path and Path(text_path).is_file():
            return "reuse_extracted_text"
        if local_path and Path(local_path).is_file():
            return "reuse_cached_file"
    text_path = str(asset.get("extracted_text_path", ""))
    if text_path and Path(text_path).is_file():
        return "reuse_extracted_text"
    local_path = str(asset.get("local_path", ""))
    if local_path and Path(local_path).is_file():
        return "extract_text_without_ocr" if asset.get("has_text_layer") else "ocr_required_review"
    if source.get("reuse_policy") == "metadata_only":
        return "metadata_only_no_download"
    if rights != "approved":
        return "rights_review_required"
    if not allow_download:
        return "download_not_authorized_by_run"
    if source.get("reuse_policy") not in {"selective_download", "approved_download"}:
        return "rights_review_required"
    return "download_single_asset"


def plan_manifest(db_path: Path | str = DEFAULT_DB, allow_download: bool = False) -> list[dict[str, str]]:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        sources = {r["source_id"]: dict(r) for r in conn.execute("SELECT * FROM resource_sources")}
        cache = {r["sha256"]: dict(r) for r in conn.execute("SELECT * FROM content_cache")}
        rows = conn.execute("SELECT * FROM resource_assets ORDER BY board,grade,subject,title").fetchall()
    plan = []
    for row in rows:
        asset = dict(row)
        source = sources[asset["source_id"]]
        action = plan_asset_action(asset, source, cache, allow_download)
        plan.append({"asset_id": asset["asset_id"], "source_id": asset["source_id"],
                     "title": asset["title"], "board": asset["board"], "grade": asset["grade"],
                     "action": action})
    return plan


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AASHA low-compute K-12 resource registry")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init"); init.add_argument("--db", type=Path, default=DEFAULT_DB)
    ingest = sub.add_parser("ingest-manifest"); ingest.add_argument("manifest", type=Path); ingest.add_argument("--db", type=Path, default=DEFAULT_DB)
    plan = sub.add_parser("plan"); plan.add_argument("--db", type=Path, default=DEFAULT_DB); plan.add_argument("--allow-download", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "init":
        print(json.dumps({"database": str(init_db(args.db)), "schema_version": SCHEMA_VERSION})); return 0
    if args.command == "ingest-manifest":
        result = ingest_manifest(json.loads(args.manifest.read_text(encoding="utf-8")), args.db)
        print(json.dumps(result, ensure_ascii=False)); return 0
    result = plan_manifest(args.db, args.allow_download)
    print(json.dumps(result, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
