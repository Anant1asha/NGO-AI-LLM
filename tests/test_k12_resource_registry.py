import hashlib
import sqlite3
from pathlib import Path

import pytest

from aasha.resource_registry.registry import (
    ingest_manifest,
    init_db,
    plan_asset_action,
    plan_manifest,
)


def sample_manifest(tmp_path: Path):
    cached = tmp_path / "cached.txt"
    cached.write_text("already extracted", encoding="utf-8")
    sha = hashlib.sha256(b"same textbook bytes").hexdigest()
    return {
        "schema_version": "1.0.0",
        "sources": [{
            "source_id": "test.source", "title": "Test", "provider": "Fixture",
            "source_type": "textbook", "canonical_url": "https://example.org/book",
            "coverage": {"grades": [6]}, "declared_license": "CC-BY-4.0",
            "rights_status": "approved", "reuse_policy": "selective_download",
            "assets": [{"external_id": "book-1", "grade": "6", "board": "TEST",
                        "sha256": sha, "extracted_text_path": str(cached),
                        "rights_status": "approved", "has_text_layer": True}]
        }]
    }


def test_init_and_manifest_upsert_are_idempotent(tmp_path):
    db = tmp_path / "registry.sqlite3"
    assert init_db(db) == db
    manifest = sample_manifest(tmp_path)
    assert ingest_manifest(manifest, db) == {"sources_upserted": 1, "assets_upserted": 1}
    assert ingest_manifest(manifest, db) == {"sources_upserted": 1, "assets_upserted": 1}
    with sqlite3.connect(db) as conn:
        assert conn.execute("select count(*) from resource_sources").fetchone()[0] == 1
        assert conn.execute("select count(*) from resource_assets").fetchone()[0] == 1


def test_existing_extracted_text_is_reused_without_compute(tmp_path):
    db = tmp_path / "registry.sqlite3"
    ingest_manifest(sample_manifest(tmp_path), db)
    assert plan_manifest(db)[0]["action"] == "reuse_extracted_text"


def test_unknown_or_conditional_rights_fail_closed():
    source = {"rights_status": "conditional", "reuse_policy": "selective_download"}
    assert plan_asset_action({"rights_status": "unknown"}, source, allow_download=True) == "rights_review_required"
    assert plan_asset_action({"rights_status": "conditional"}, source, allow_download=True) == "rights_review_required"
    assert plan_asset_action({"rights_status": "approved"}, source, allow_download=False) == "download_not_authorized_by_run"
    assert plan_asset_action({"rights_status": "approved"}, source, allow_download=True) == "download_single_asset"


def test_metadata_only_source_never_downloads():
    source = {"rights_status": "conditional", "reuse_policy": "metadata_only"}
    assert plan_asset_action({"rights_status": "conditional"}, source, allow_download=True) == "metadata_only_no_download"


def test_manifest_rejects_invalid_schema_and_hash(tmp_path):
    with pytest.raises(ValueError):
        ingest_manifest({"schema_version": "9", "sources": []}, tmp_path / "db.sqlite3")
    manifest = sample_manifest(tmp_path)
    manifest["sources"][0]["assets"][0]["sha256"] = "not-a-hash"
    with pytest.raises(ValueError):
        ingest_manifest(manifest, tmp_path / "db.sqlite3")


def test_duplicate_hash_cache_is_shared_across_assets(tmp_path):
    db = tmp_path / "registry.sqlite3"
    manifest = sample_manifest(tmp_path)
    second = dict(manifest["sources"][0])
    second["source_id"] = "test.source.2"
    second["assets"] = [dict(second["assets"][0], external_id="book-copy")]
    manifest["sources"].append(second)
    ingest_manifest(manifest, db)
    with sqlite3.connect(db) as conn:
        assert conn.execute("select count(*) from content_cache").fetchone()[0] == 1


def test_conditional_asset_cannot_reuse_cached_text(tmp_path):
    cached = tmp_path / "conditional.txt"
    cached.write_text("restricted source text", encoding="utf-8")
    source = {"rights_status": "conditional", "reuse_policy": "selective_download"}
    asset = {"rights_status": "conditional", "extracted_text_path": str(cached)}
    assert plan_asset_action(asset, source) == "rights_review_required"
