import json
import sqlite3
from pathlib import Path

import pytest

from aasha.resource_registry import acquisition
from aasha.resource_registry.coverage import audit_coverage
from aasha.resource_registry.registry import init_db, ingest_manifest


def write_config(path: Path):
    sources = []
    for source_id, title, url, provider, kind, licence in [
        ("hf.indian-school-textbooks-corpus", "HF", "https://huggingface.co/datasets/saisriteja/indian-school-textbooks-corpus", "HF", "dataset", "mixed"),
        ("github.project-anuvaad.anuvaad-ocr-corpus", "Anuvaad", "https://github.com/project-anuvaad/anuvaad-ocr-corpus", "GitHub", "corpus", "CC-BY-4.0"),
        ("diksha.platform.resources", "DIKSHA", "https://diksha.gov.in/", "DIKSHA", "platform", "per-resource"),
    ]:
        sources.append({"source_id": source_id, "title": title, "provider": provider,
            "source_type": kind, "canonical_url": url, "coverage": {},
            "declared_license": licence, "rights_status": "conditional",
            "reuse_policy": "metadata_only"})
    path.write_text(json.dumps({"schema_version": "1.0.0", "sources": sources}), encoding="utf-8")


def write_requirements(path: Path):
    path.write_text(json.dumps({"schema_version": "1.0.0", "boards": ["NCERT"],
        "subjects": ["Mathematics"], "mediums": ["English"],
        "academic_years": ["2026-27"], "grades": list(range(1, 13))}), encoding="utf-8")


def test_huggingface_acquisition_records_listing_and_provenance(tmp_path, monkeypatch):
    config = tmp_path / "sources.json"
    write_config(config)
    db = tmp_path / "registry.sqlite3"
    payload = {"sha": "revision-123", "siblings": [
        {"rfilename": "Class-6/Mathematics.pdf"},
        {"rfilename": "README.md"},
        {"rfilename": "weights/model.bin"}],
        "cardData": {"license": "other"}}
    raw = json.dumps(payload).encode()
    monkeypatch.setattr(acquisition, "_json_request", lambda url: (payload, raw, {}))
    monkeypatch.setattr(acquisition, "_request", lambda url, accept="application/json": (b"index metadata only", {}))
    result = acquisition.acquire_huggingface_dataset(config_path=config, db_path=db)
    assert result["assets_upserted"] == 2
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT count(*) FROM manifest_snapshots").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM resource_assets").fetchone()[0] == 2
        assert conn.execute("SELECT DISTINCT rights_status FROM resource_assets").fetchone()[0] == "conditional"
        snapshot = conn.execute("SELECT metadata_json FROM manifest_snapshots").fetchone()[0]
        assert "manifest_documents" in snapshot and "README.md" in snapshot


def test_huggingface_adapter_rejects_unapproved_dataset_id(tmp_path):
    config = tmp_path / "sources.json"
    write_config(config)
    with pytest.raises(acquisition.AcquisitionError):
        acquisition.acquire_huggingface_dataset("other/dataset", config_path=config, db_path=tmp_path/"db")


def test_metadata_request_host_allowlist_blocks_other_domains():
    with pytest.raises(acquisition.AcquisitionError):
        acquisition._request("https://example.org/private")


def test_anuvaad_parser_extracts_explicit_class_links():
    readme = """# Anuvaad OCR Corpus
## English
| Educational | NCERT | [Class-1](https://example.org/en1.zip) |
## Hindi
| Educational | NCERT | [Class-6](https://example.org/hi6.zip) |
"""
    items = acquisition._parse_anuvaad_readme(readme)
    assert len(items) == 2
    assert {item["metadata"]["language_heading"] for item in items} == {"English", "Hindi"}
    assert all(item["rights_status"] == "conditional" for item in items)


def test_diksha_import_keeps_rights_conditional(tmp_path):
    config = tmp_path / "sources.json"
    write_config(config)
    export = tmp_path / "diksha.json"
    export.write_text(json.dumps({"items": [{
        "identifier": "id-1", "name": "Book", "board": "NCERT",
        "gradeLevel": "6", "subject": "Mathematics", "medium": "English",
        "license": "CC-BY-NC-ND-4.0", "attributions": ["Author"]}]}), encoding="utf-8")
    result = acquisition.import_diksha_export(export, config, tmp_path/"registry.sqlite3")
    assert result["assets_upserted"] == 1
    with sqlite3.connect(tmp_path/"registry.sqlite3") as conn:
        assert conn.execute("SELECT rights_status FROM resource_assets").fetchone()[0] == "conditional"


def test_coverage_counts_gaps_and_rights_unverified_separately(tmp_path):
    db = tmp_path / "registry.sqlite3"
    init_db(db)
    requirements = tmp_path / "requirements.json"
    write_requirements(requirements)
    ingest_manifest({"schema_version": "1.0.0", "sources": [{
        "source_id": "approved.source", "title": "Source", "provider": "Test",
        "source_type": "book", "canonical_url": "https://example.org",
        "coverage": {}, "declared_license": "CC-BY-4.0",
        "rights_status": "approved", "reuse_policy": "selective_download",
        "assets": [{"external_id": "asset1", "board": "NCERT", "grade": "Class 6",
            "subject": "Mathematics", "medium": "English", "academic_year": "2026-27",
            "rights_status": "conditional", "metadata": {"edition": "2026-27"}}]
    }]}, db)
    result = audit_coverage(db, requirements)
    assert result["expected_cells"] == 12
    assert result["totals"]["metadata_present_rights_unverified"] == 1
    assert result["totals"]["gap"] == 11
    assert result["metadata_presence_ratio"] == pytest.approx(1/12)


def test_coverage_requires_exact_academic_year_and_does_not_infer_grade(tmp_path):
    db = tmp_path / "registry.sqlite3"
    init_db(db)
    requirements = tmp_path / "requirements.json"
    write_requirements(requirements)
    ingest_manifest({"schema_version": "1.0.0", "sources": [{
        "source_id": "source", "title": "Source", "provider": "Test",
        "source_type": "book", "canonical_url": "https://example.org",
        "coverage": {"grades": [1, 2, 3, 4, 5, 6]}, "declared_license": "unknown",
        "rights_status": "conditional", "reuse_policy": "metadata_only",
        "assets": [{"external_id": "no-grade", "board": "NCERT", "subject": "Mathematics",
            "medium": "English", "academic_year": "2026-27", "rights_status": "conditional"},
            {"external_id": "old-year", "board": "NCERT", "grade": "6", "subject": "Mathematics",
             "medium": "English", "academic_year": "2025-26", "rights_status": "conditional"}]
    }]}, db)
    result = audit_coverage(db, requirements)
    assert result["totals"]["gap"] == 12


def test_requirements_reject_duplicate_or_out_of_range_grades(tmp_path):
    db = tmp_path / "registry.sqlite3"
    init_db(db)
    requirements = tmp_path / "requirements.json"
    write_requirements(requirements)
    bad = json.loads(requirements.read_text())
    bad["grades"] = [1, 1, 13]
    requirements.write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        audit_coverage(db, requirements)


def test_coverage_flags_missing_edition_as_unverified(tmp_path):
    db = tmp_path / "registry.sqlite3"
    init_db(db)
    requirements = tmp_path / "requirements.json"
    write_requirements(requirements)
    ingest_manifest({"schema_version": "1.0.0", "sources": [{
        "source_id": "source", "title": "Source", "provider": "Test",
        "source_type": "book", "canonical_url": "https://example.org",
        "coverage": {}, "declared_license": "CC-BY-4.0",
        "rights_status": "approved", "reuse_policy": "selective_download",
        "assets": [{"external_id": "book", "board": "NCERT", "grade": "6",
            "subject": "Mathematics", "medium": "English", "academic_year": "2026-27",
            "rights_status": "approved"}]
    }]}, db)
    result = audit_coverage(db, requirements)
    assert result["totals"]["metadata_present_edition_unverified"] == 1
