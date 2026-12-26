import json
from pathlib import Path
from unittest.mock import patch

import pytest

from aasha.unified_dataset.pipeline import scan_mounts
from aasha.unified_dataset import source_scout


def test_mount_scan_reads_structured_schema_but_never_opens_pdf(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "samples.csv").write_text("question,answer\nWhat?,Yes\n", encoding="utf-8")
    (root / "book.pdf").write_bytes(b"this must never be parsed")
    (root / "model.gguf").write_bytes(b"opaque")
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps({
        "kaggle_datasets": [{"kaggle_id": "owner/data"}],
        "attached_models": [{"model_id": "owner/model"}]
    }), encoding="utf-8")
    result = scan_mounts(root, catalog)
    assert result["pdf_files_not_opened"] == 1
    assert result["model_weight_files_metadata_only"] == 1
    assert result["structured_schema_samples"][0]["columns"] == ["question", "answer"]
    assert all(not item["path"].endswith(".pdf") for item in result["files"])


def test_scout_compacts_huggingface_metadata_without_payload_download():
    source = {
        "source_id": "hf.test", "kind": "huggingface_dataset",
        "canonical_url": "https://huggingface.co/datasets/test/data",
        "api_url": "https://huggingface.co/api/datasets/test/data",
        "declared_license": "Apache-2.0"
    }
    payload = {"id": "test/data", "sha": "abc123", "siblings": [{"rfilename": "README.md"}],
               "tags": ["task_categories:question-answering"], "downloads": 10}
    raw = json.dumps(payload).encode()
    with patch.object(source_scout, "_fetch_json", return_value=(payload, raw)):
        result = source_scout._compact(source, payload, raw)
    assert result["upstream_revision"] == "abc123"
    assert result["metadata"]["file_count"] == 1
    assert result["payload_downloaded"] is False
    assert result["code_executed"] is False


def test_scout_rejects_non_allowlisted_url():
    with pytest.raises(source_scout.ScoutError):
        source_scout._fetch_json("https://example.org/dataset")


def test_catalog_scout_marks_sources_without_api_for_manual_review(tmp_path):
    catalog = {
        "candidate_datasets": [],
        "engineering_sources": [],
        "multimedia_asset_sources": [{
            "source_id": "asset.catalogue", "kind": "asset_catalogue",
            "canonical_url": "https://example.org/assets", "api_url": None
        }]
    }
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(catalog), encoding="utf-8")
    result = source_scout.scout_catalog(path)
    assert result["manual_review_required"] == 1
    assert result["metadata_retrieved"] == 0
